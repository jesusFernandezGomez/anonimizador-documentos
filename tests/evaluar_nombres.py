"""Mide la detección de nombres en los corpus de tests/datos (precisión = cuántos de los detectados son nombres
de verdad; cobertura = cuántos nombres de verdad se detectan). Uso: python tests/evaluar_nombres.py"""
import re
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from pathlib import Path
from anonimizador.detectores import Anonimizador, DetectorNombresIA, _detecta_nombres, crear_detector_nombres

def cargar(archivo="nombres_eval.txt"):
    casos = []
    for linea in (Path(__file__).parent / "datos" / archivo).read_text(encoding="utf-8").splitlines():
        if not linea.strip() or linea.startswith("#"):
            continue
        oro, texto, pos = [], "", 0
        for m in re.finditer(r"\[\[(.+?)\]\]", linea):
            texto += linea[pos:m.start()]
            oro.append((len(texto), len(texto) + len(m.group(1))))
            texto += m.group(1)
            pos = m.end()
        texto += linea[pos:]
        casos.append((texto, oro))
    return casos

def medir(fn, casos):
    tp = fp = perdidos = 0
    for texto, oro in casos:
        pred = [(h.inicio, h.fin) for h in fn(texto)]
        tp += sum(1 for p in pred if any(p[0] < o[1] and o[0] < p[1] for o in oro))
        fp += sum(1 for p in pred if not any(p[0] < o[1] and o[0] < p[1] for o in oro))
        perdidos += sum(1 for o in oro if not any(p[0] < o[1] and o[0] < p[1] for p in pred))
    n = sum(len(o) for _, o in casos)
    return (tp / (tp + fp) if tp + fp else 1.0), (n - perdidos) / n


def evaluar(nombre, fn, casos, ver=False):
    tp = fp = fn_ = 0
    fps, fns = [], []
    for texto, oro in casos:
        pred = [(h.inicio, h.fin) for h in fn(texto)]
        for p in pred:
            if any(p[0] < o[1] and o[0] < p[1] for o in oro):
                tp += 1
            else:
                fp += 1; fps.append(texto[p[0]:p[1]])
        for o in oro:
            if not any(p[0] < o[1] and o[0] < p[1] for p in pred):
                fn_ += 1; fns.append(texto[o[0]:o[1]])
    n_oro = sum(len(o) for _, o in casos)
    prec = tp / (tp + fp) if tp + fp else 1
    rec = (n_oro - fn_) / n_oro
    print(f"{nombre:22s} aciertos={tp:3d} falsos_positivos={fp:3d} nombres_perdidos={fn_:2d}/{n_oro}  precisión={prec:.0%} cobertura={rec:.0%}")
    if ver:
        print("   FP:", sorted(set(fps)))
        print("   FN:", fns)

if __name__ == "__main__":
    ia = crear_detector_nombres()

    def completo(t):
        an = Anonimizador({"PERSONA"}, ia=ia)
        return [h for h in an.hallazgos(t) if h.tipo == "PERSONA"]
    for archivo in ("nombres_eval.txt", "nombres_control.txt"):
        print("==", archivo)
        casos = cargar(archivo)
        evaluar("solo IA", ia.detecta, casos, True)
        evaluar("solo reglas", _detecta_nombres, casos, True)
        evaluar("completo", completo, casos, True)
