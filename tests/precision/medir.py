"""Mide aciertos y falsas alarmas de la detección sobre los corpus inventados.

Uso:  python tests/precision/medir.py [--markdown salida.md] [--comparar]
--comparar mide también las alternativas de IA (sin IA, spaCy, RoBERTa) para elegir modelo."""
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from anonimizador import __version__  # noqa: E402
from anonimizador.detectores import CATEGORIAS, Anonimizador  # noqa: E402
from evaluar_nombres import cargar  # noqa: E402
from precision.corpus import NOMBRES_RAROS, generar  # noqa: E402

TIPOS = ("PERSONA", "DNI", "EMAIL", "TELEFONO", "IBAN", "NSS", "DIRECCION", "CP", "FECHA_NAC")


def casos_nombres():
    """Corpus escritos a mano (solo nombres de persona)."""
    out = []
    for archivo in ("nombres_eval.txt", "nombres_control.txt"):
        out += [(t, [(a, b, "PERSONA") for a, b in oro]) for t, oro in cargar(archivo)]
    return out


def medir(ia, casos, tipos=TIPOS):
    activas = set(CATEGORIAS) - {"FECHA"}
    cuenta = {t: {"tp": 0, "fp": 0, "fn": 0, "oro": 0} for t in tipos}
    falsos, perdidos = [], []
    raros = {"oro": 0, "fn": 0}
    t0 = time.perf_counter()
    for texto, oro in casos:
        an = Anonimizador(activas, ia=ia)
        pred = [(h.inicio, h.fin, h.tipo) for h in an.hallazgos(texto) if h.tipo in tipos]
        for a, b, tp in oro:
            if tp not in cuenta:
                continue
            cuenta[tp]["oro"] += 1
            ok = any(p[2] == tp and p[0] < b and a < p[1] for p in pred)
            if not ok:
                cuenta[tp]["fn"] += 1
                perdidos.append((tp, texto[a:b]))
            if tp == "PERSONA" and any(r.split()[-1] in texto[a:b] or r.split()[0] == texto[a:b] for r in NOMBRES_RAROS):
                raros["oro"] += 1
                raros["fn"] += 0 if ok else 1
        for a, b, tp in pred:
            if any(o[2] == tp and o[0] < b and a < o[1] for o in oro):
                cuenta[tp]["tp"] += 1
            else:
                cuenta[tp]["fp"] += 1
                falsos.append((tp, texto[a:b]))
    segundos = time.perf_counter() - t0
    return cuenta, falsos, perdidos, raros, segundos


def resumen(cuenta):
    tp = sum(c["tp"] for c in cuenta.values())
    fp = sum(c["fp"] for c in cuenta.values())
    oro = sum(c["oro"] for c in cuenta.values())
    fn = sum(c["fn"] for c in cuenta.values())
    return (tp / (tp + fp) if tp + fp else 1.0), ((oro - fn) / oro if oro else 1.0), fp, fn, oro


def pct(x):
    return f"{x * 100:.1f} %"


def alternativas():
    from anonimizador.detectores import DetectorNombresIA, DetectorNombresTransformer
    alts = [("Sin IA (solo reglas)", None)]
    sp = DetectorNombresIA()
    if sp.disponible:
        alts.append(("spaCy es_core_news_md", sp))
    tr = DetectorNombresTransformer()
    if tr.disponible:
        alts.append(("RoBERTa-BNE (ONNX)", tr))
        alts.append(("RoBERTa-BNE (ONNX, estricto)", DetectorNombresTransformer(estricto=True)))
    return alts


def main():
    args = sys.argv[1:]
    generados = generar()
    manuales = casos_nombres()
    lineas = []
    if "--comparar" in args:
        print(f"{'Alternativa':32s} {'Nombres: precisión':>19s} {'cobertura':>10s} {'raros':>7s} "
              f"{'Todo: precisión':>16s} {'cobertura':>10s} {'segundos':>9s}")
        for nombre, ia in alternativas():
            c1, f1, p1, r1, s1 = medir(ia, manuales + generados, ("PERSONA",))
            c2, f2, p2, r2, s2 = medir(ia, generados)
            pp, cp, *_ = resumen(c1)
            pt, ct, *_ = resumen(c2)
            raro = 1 - r1["fn"] / r1["oro"] if r1["oro"] else 1
            print(f"{nombre:32s} {pct(pp):>19s} {pct(cp):>10s} {pct(raro):>7s} {pct(pt):>16s} {pct(ct):>10s} {s1 + s2:9.1f}")
            if "-v" in args:
                print("   falsos:", sorted(set(x for t, x in f1))[:40])
                print("   perdidos:", sorted(set(x for t, x in p1))[:40])
        return
    from anonimizador.detectores import DetectorNombresIA, DetectorNombresTransformer
    ia = DetectorNombresTransformer()
    if not ia.disponible:
        ia = DetectorNombresIA()
    nombre_ia = "RoBERTa-BNE (ONNX)" if isinstance(ia, DetectorNombresTransformer) else "spaCy"
    cuenta, falsos, perdidos, raros, seg = medir(ia if ia.disponible else None, generados)
    cn, fn_, pn, rn, _ = medir(ia if ia.disponible else None, manuales, ("PERSONA",))
    lineas += [f"# Informe de precisión · versión {__version__}", "",
               "Medido automáticamente al publicar cada versión, sobre documentos **100 % inventados** "
               f"({len(generados)} textos generados de 12 tipos y {len(manuales)} frases escritas a mano). "
               f"IA de nombres: {nombre_ia}.", "",
               "- **Precisión**: de lo que el programa oculta, cuánto era de verdad un dato personal "
               "(lo demás son falsas alarmas).",
               "- **Cobertura**: de los datos personales que había, cuántos se ocultaron "
               "(lo demás se habrían quedado a la vista).", "",
               "| Tipo de dato | Casos | Precisión | Cobertura | Falsas alarmas | Sin ocultar |",
               "|---|---:|---:|---:|---:|---:|"]
    from anonimizador.detectores import CATEGORIAS as C
    for t in TIPOS:
        c = cuenta[t]
        if t == "PERSONA":
            for k in c:
                c[k] += cn["PERSONA"][k]
        p = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else 1
        r = (c["oro"] - c["fn"]) / c["oro"] if c["oro"] else 1
        lineas.append(f"| {C[t][1]} | {c['oro']} | {pct(p)} | {pct(r)} | {c['fp']} | {c['fn']} |")
    tot = {k: sum(cuenta[t][k] for t in TIPOS) for k in ("tp", "fp", "fn", "oro")}
    p = tot["tp"] / (tot["tp"] + tot["fp"])
    r = (tot["oro"] - tot["fn"]) / tot["oro"]
    raro = 1 - (raros["fn"] + rn["fn"]) / max(1, raros["oro"] + rn["oro"])
    lineas += [f"| **Total** | **{tot['oro']}** | **{pct(p)}** | **{pct(r)}** | **{tot['fp']}** | **{tot['fn']}** |", "",
               f"Nombres poco comunes (que no están en las listas internas): cobertura {pct(raro)}.", "",
               "Los datos con formato fijo (DNI, IBAN, teléfonos…) suelen salir casi perfectos porque su forma es muy "
               "reconocible; lo difícil son los nombres, por eso hay más casos de nombres y frases escritas a mano "
               "con trampas (empresas, lugares, cargos, productos, fiestas).", "",
               "Ningún método automático es perfecto: revisa siempre el resultado antes de compartirlo. "
               "Los textos de prueba están en `tests/precision/corpus.py` y `tests/datos/`; puedes repetir la medición "
               "con `python tests/precision/medir.py`.", ""]
    malos = sorted(set(f"{t}: «{x}»" for t, x in falsos + fn_))
    sin = sorted(set(f"{t}: «{x}»" for t, x in perdidos + pn))
    if malos:
        lineas += ["<details><summary>Falsas alarmas</summary>", ""] + [f"- {m}" for m in malos] + ["", "</details>", ""]
    if sin:
        lineas += ["<details><summary>Datos que se quedaron sin ocultar</summary>", ""] + [f"- {m}" for m in sin] + ["", "</details>", ""]
    texto = "\n".join(lineas)
    if "--markdown" in args:
        Path(args[args.index("--markdown") + 1]).write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
