# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Descarga la IA local de nombres (RoBERTa-BNE CAPITEL NER «plus», ONNX cuantizado) en modelo_nombres/.

Se descarga una revisión fija y se comprueba la huella SHA-256 de cada archivo, así que el instalador
siempre lleva exactamente el mismo modelo. Solo hace falta para compilar; el programa no se conecta a nada."""
import hashlib
import sys
import urllib.request
from pathlib import Path

REPO = "SantiMB/roberta-base-bne-capitel-ner-plus-ONNX"
REVISION = "ab5d7da522c382bf2b7a050039dc4fce4702e00b"
ARCHIVOS = {  # destino: (origen, sha256)
    "config.json": ("config.json", "a90475b71b48d40d869d5a7f3fcecf8ddd25dd4c7236f867adff574c167013d8"),
    "tokenizer.json": ("tokenizer.json", "7dced0d365b08173bcc280fb7c93c1c43a4ee6b3f87dd7848f337c1de51e4896"),
    "model.onnx": ("onnx/model_quantized.onnx", "f20e4d90e6f722fcabfe7613da47527ac6594ef20df696bcbd92db1d437f55f1"),
}
AVISO = """IA local de nombres del Anonimizador de documentos

Modelo: PlanTL-GOB-ES/roberta-base-bne-capitel-ner-plus (RoBERTa-BNE, proyecto MarIA, Plan de Tecnologías
del Lenguaje del Gobierno de España / Barcelona Supercomputing Center), ajustado para reconocer entidades
con el corpus CAPITEL. Conversión a ONNX cuantizado: {repo} (revisión {rev}).
Licencia: Apache License 2.0 - https://www.apache.org/licenses/LICENSE-2.0
"""


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def main(destino="modelo_nombres"):
    carpeta = Path(destino)
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, (origen, huella) in ARCHIVOS.items():
        ruta = carpeta / nombre
        if ruta.exists() and sha256(ruta) == huella:
            print(f"{nombre}: ya descargado")
            continue
        url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{origen}"
        print(f"Descargando {nombre}…")
        tmp = ruta.with_suffix(ruta.suffix + ".part")
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
            while True:
                bloque = r.read(1 << 20)
                if not bloque:
                    break
                f.write(bloque)
        if sha256(tmp) != huella:
            tmp.unlink()
            sys.exit(f"ERROR: la huella de {nombre} no coincide; no se usa el archivo.")
        tmp.replace(ruta)
    (carpeta / "LEEME.txt").write_text(AVISO.format(repo=REPO, rev=REVISION), encoding="utf-8")
    print("Modelo de nombres listo en", carpeta.resolve())


if __name__ == "__main__":
    main(*sys.argv[1:])
