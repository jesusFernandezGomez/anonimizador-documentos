# Informe de precisión · versión 4.6.0

Medido automáticamente al publicar cada versión, sobre documentos **100 % inventados** (180 textos generados de 12 tipos y 163 frases escritas a mano). IA de nombres: RoBERTa-BNE (ONNX).

- **Precisión**: de lo que el programa oculta, cuánto era de verdad un dato personal (lo demás son falsas alarmas).
- **Cobertura**: de los datos personales que había, cuántos se ocultaron (lo demás se habrían quedado a la vista).

| Tipo de dato | Casos | Precisión | Cobertura | Falsas alarmas | Sin ocultar |
|---|---:|---:|---:|---:|---:|
| Nombres de personas | 345 | 97.9 % | 99.7 % | 7 | 1 |
| DNI / NIE | 75 | 100.0 % | 100.0 % | 0 | 0 |
| Correos electrónicos | 30 | 100.0 % | 100.0 % | 0 | 0 |
| Teléfonos | 60 | 100.0 % | 100.0 % | 0 | 0 |
| Cuentas bancarias | 30 | 100.0 % | 100.0 % | 0 | 0 |
| Nº Seguridad Social | 30 | 100.0 % | 100.0 % | 0 | 0 |
| Direcciones postales | 30 | 100.0 % | 100.0 % | 0 | 0 |
| Códigos postales | 30 | 100.0 % | 100.0 % | 0 | 0 |
| Fechas de nacimiento | 15 | 100.0 % | 100.0 % | 0 | 0 |
| **Total** | **645** | **98.9 %** | **99.8 %** | **7** | **1** |

Nombres poco comunes (que no están en las listas internas): cobertura 100.0 %.

Los datos con formato fijo (DNI, IBAN, teléfonos…) suelen salir casi perfectos porque su forma es muy reconocible; lo difícil son los nombres, por eso hay más casos de nombres y frases escritas a mano con trampas (empresas, lugares, cargos, productos, fiestas).

Ningún método automático es perfecto: revisa siempre el resultado antes de compartirlo. Los textos de prueba están en `tests/precision/corpus.py` y `tests/datos/`; puedes repetir la medición con `python tests/precision/medir.py`.

<details><summary>Falsas alarmas</summary>

- PERSONA: «Goldman Sachs»
- PERSONA: «Goldman»

</details>

<details><summary>Datos que se quedaron sin ocultar</summary>

- PERSONA: «Inés»

</details>
