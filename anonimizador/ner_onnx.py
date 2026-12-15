# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""IA local de nombres basada en RoBERTa-BNE (modelo en español del proyecto MarIA / PlanTL, licencia Apache-2.0),
ajustado para reconocer entidades (CAPITEL) y convertido a ONNX cuantizado. Funciona sin Internet con
onnxruntime y tokenizers, sin PyTorch."""
import json
import re
import sys
from pathlib import Path

CARPETA_MODELO = "modelo_nombres"


def carpeta_modelo():
    """Busca el modelo junto al programa (instalado), en el paquete (desarrollo) o en ANONIMIZADOR_MODELO."""
    import os
    candidatos = []
    if os.environ.get("ANONIMIZADOR_MODELO"):
        candidatos.append(Path(os.environ["ANONIMIZADOR_MODELO"]))
    if getattr(sys, "frozen", False):
        candidatos += [Path(sys.executable).parent / CARPETA_MODELO, Path(getattr(sys, "_MEIPASS", "")) / CARPETA_MODELO]
    candidatos.append(Path(__file__).resolve().parent.parent / CARPETA_MODELO)
    for c in candidatos:
        if (c / "model.onnx").exists() and (c / "tokenizer.json").exists():
            return c
    return None


class NerOnnx:
    """Reconocedor de entidades RoBERTa-BNE ejecutado con ONNX Runtime (sin PyTorch).

    El modelo admite como mucho 512 tokens, así que los textos largos se procesan en ventanas de 510 tokens
    que avanzan de 400 en 400; en la zona solapada se queda la predicción del centro de la ventana, que tiene
    más contexto. Las etiquetas son BIOES (B-PER, I-PER, E-PER, S-PER...); solo interesan las de persona.
    """
    MAX_TOKENS = 510
    PASO = 400

    def __init__(self, carpeta=None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        carpeta = Path(carpeta) if carpeta else carpeta_modelo()
        if carpeta is None:
            raise FileNotFoundError("modelo de nombres no encontrado")
        cfg = json.loads((carpeta / "config.json").read_text(encoding="utf-8"))
        self.etiquetas = {int(k): v for k, v in cfg["id2label"].items()}
        self.tok = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        opciones = ort.SessionOptions()
        opciones.intra_op_num_threads = max(1, min(4, (__import__("os").cpu_count() or 2)))
        self.sesion = ort.InferenceSession(str(carpeta / "model.onnx"), opciones, providers=["CPUExecutionProvider"])
        self.entradas = {i.name for i in self.sesion.get_inputs()}

    def _predecir(self, ids):
        """Ejecuta el modelo sobre una lista de ids de tokens y devuelve la etiqueta más probable de cada uno."""
        import numpy as np
        x = np.array([ids], dtype=np.int64)
        feed = {"input_ids": x, "attention_mask": np.ones_like(x)}
        if "token_type_ids" in self.entradas:
            feed["token_type_ids"] = np.zeros_like(x)
        logits = self.sesion.run(None, feed)[0][0]
        return logits.argmax(-1)

    def personas(self, texto):
        """Devuelve [(inicio, fin, texto)] de las personas encontradas."""
        res = []
        # se procesa por bloques de líneas para no mezclar celdas o líneas de formulario
        for m in re.finditer(r"[^\n]+", texto):
            res += self._personas_bloque(m.group(0), m.start())
        return res

    def _personas_bloque(self, texto, desplazamiento):
        """Personas de una sola línea: tokeniza, predice por ventanas y une los tokens de persona en tramos."""
        if not texto.strip():
            return []
        enc = self.tok.encode(texto, add_special_tokens=False)
        ids, offs = enc.ids, enc.offsets
        cls_id, sep_id = self.tok.token_to_id("<s>"), self.tok.token_to_id("</s>")
        etiq = [None] * len(ids)
        ini = 0
        while ini < len(ids):
            fin = min(len(ids), ini + self.MAX_TOKENS)
            pred = self._predecir([cls_id] + ids[ini:fin] + [sep_id])[1:-1]
            for k, p in enumerate(pred):
                if etiq[ini + k] is None or k < self.MAX_TOKENS - (self.MAX_TOKENS - self.PASO) // 2:
                    etiq[ini + k] = self.etiquetas[int(p)]
            if fin == len(ids):
                break
            ini += self.PASO
        spans, actual = [], None
        for (a, b), e in zip(offs, etiq):
            if a == b:
                continue
            es_per = e.endswith("-PER")
            # continuación de la misma palabra (sin espacio entre tokens)
            pegado = actual is not None and a == actual[1]
            if es_per and (e[0] in "BS" and not pegado or actual is None):
                if actual:
                    spans.append(actual)
                actual = [a, b]
            elif es_per or (pegado and actual is not None):
                actual[1] = b
            else:
                if actual:
                    spans.append(actual)
                actual = None
            if actual and e in ("E-PER", "S-PER"):
                # el siguiente token puede ser continuación de la palabra; se cierra al ver uno separado
                pass
        if actual:
            spans.append(actual)
        salida = []
        for a, b in spans:
            frag = texto[a:b]
            izq = len(frag) - len(frag.lstrip())
            frag = frag.strip()
            if len(frag) >= 2:
                salida.append((desplazamiento + a + izq, desplazamiento + a + izq + len(frag), frag))
        return salida
