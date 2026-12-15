# 2. Diseño

Este documento describe la arquitectura con diagramas (Mermaid, que GitHub muestra directamente). El detalle de
cada algoritmo está en [ARQUITECTURA.md](../ARQUITECTURA.md).

## 2.1 Vista de contexto

```mermaid
flowchart LR
    U([Usuario]) -- documentos --> A[Anonimizador<br/>en su PC]
    A -- documentos anonimizados --> U
    U -- sube los anonimizados --> IA[(Herramienta de IA)]
    IA -- respuesta con etiquetas --> U
    U -- respuesta --> A
    A -- respuesta con datos reales --> U
    A -. opcional: ¿hay versión nueva? .-> GH[(GitHub Releases<br/>página pública)]
```

El programa nunca habla con la herramienta de IA: es el usuario quien sube los archivos. La única conexión de
red (opcional) es la consulta de versiones.

## 2.2 Vista de componentes

```mermaid
flowchart TB
    subgraph Interfaz
        APP[app.py<br/>ventana, pestañas, hilos]
        I18N[i18n.py<br/>textos es/en]
    end
    subgraph Nucleo[Núcleo de anonimización]
        DET[detectores.py<br/>detectar, Anonimizador, Restaurador]
        NER[ner_onnx.py<br/>RoBERTa-BNE con ONNX Runtime]
        NOM[nombres.py<br/>listas]
        SEU[seudonimos.py]
    end
    subgraph Formatos
        PRO[procesadores.py<br/>PDF, Office, ODF, correo, CSV, TXT]
        LIM[limpieza.py<br/>datos ocultos]
        IMG[imagenes.py<br/>OCR, caras, firmas]
    end
    subgraph Verificacion[Verificación y salida]
        COM[comprobacion.py]
        INF[informe.py]
    end
    ACT[actualizaciones.py]

    APP --> DET & PRO & COM & INF & ACT & I18N
    DET --> NER & NOM & SEU
    PRO --> DET & LIM & IMG
    LIM --> DET
    IMG --> DET
    COM --> DET
```

Dependencias externas principales: PyMuPDF (PDF y OCR con Tesseract), python-docx, python-pptx, openpyxl, lxml,
extract-msg, OpenCV, Pillow, ONNX Runtime, tokenizers y customtkinter.

**Reglas de dependencia:** el núcleo (`detectores`, `seudonimos`, `ner_onnx`) no conoce la interfaz ni los
formatos de archivo; los procesadores solo usan la interfaz pública del anonimizador (`hallazgos`, `etiqueta`,
`anonimizar_texto`). Gracias a eso `Restaurador`, que tiene la misma interfaz, reutiliza todos los procesadores.

## 2.3 Modelo de clases

```mermaid
classDiagram
    class Hallazgo {
        +int inicio
        +int fin
        +str tipo
        +str texto
    }
    class Anonimizador {
        +set activas
        +str modo
        +dict tabla
        +dict originales
        +set excluidas_claves
        +dict forzados
        +hallazgos(texto, ocr) list~Hallazgo~
        +etiqueta(tipo, texto, contexto) str
        +anonimizar_texto(texto) tuple
        +excluir(etiqueta)
        +correspondencias_clave() dict
    }
    class Restaurador {
        +dict originales
        +hallazgos(texto, ocr) list~Hallazgo~
        +etiqueta(tipo, texto, contexto) str
        +anonimizar_texto(texto) tuple
    }
    class DetectorNombresTransformer {
        +bool disponible
        +detecta(texto) list~Hallazgo~
    }
    class NerOnnx {
        +personas(texto) list
    }
    class GeneradorSeudonimos {
        +generar(tipo, original) str
    }
    class Sospecha {
        +str archivo
        +str tipo
        +str texto
        +str donde
    }
    Anonimizador --> DetectorNombresTransformer : ia
    DetectorNombresTransformer --> NerOnnx
    Anonimizador --> GeneradorSeudonimos : modo seudónimo
    Anonimizador ..> Hallazgo : crea
    Restaurador ..> Hallazgo : crea
```

`Anonimizador` y `Restaurador` no comparten una clase base: siguen el mismo protocolo (*duck typing*), que es lo
que esperan los procesadores.

## 2.4 Secuencia: anonimizar documentos

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as App (hilo principal)
    participant T as Hilo de trabajo
    participant P as procesadores
    participant A as Anonimizador
    participant C as comprobacion

    U->>V: Analizar documentos
    V->>A: crear con los ajustes
    V->>T: _trabajo("analisis")
    loop cada archivo
        T->>P: anonimizar_archivo(original, temporal)
        P->>A: hallazgos() / etiqueta()
    end
    T-->>V: cola ("analisis")
    V->>U: tabla de revisión
    U->>V: desmarca, añade, Guardar
    V->>A: excluir() lo desmarcado
    V->>T: _trabajo("guardar")
    loop cada archivo
        T->>P: anonimizar_archivo(original, destino)
    end
    T->>C: comprobar(salidas)
    T->>T: guardar clave e informe
    T-->>V: cola ("guardar")
    V->>U: resultado y aviso de la comprobación
```

## 2.5 Estados de la pestaña «Documentos»

```mermaid
stateDiagram-v2
    [*] --> Paso1
    Paso1: 1 · Elegir archivos y ajustes
    Analizando: Analizando (segundo plano)
    Paso2: 2 · Revisión
    Guardando: Guardando y comprobando
    Paso3: 3 · Resultado

    Paso1 --> Analizando: Analizar
    Analizando --> Paso2: terminado
    Analizando --> Paso1: ningún archivo procesado
    Paso2 --> Analizando: añadir dato a mano
    Paso2 --> Paso1: Volver
    Paso2 --> Guardando: Guardar
    Guardando --> Paso3
    Paso3 --> Guardando: ocultar lo que encontró la comprobación
    Paso3 --> Paso1: Anonimizar otros archivos
```

## 2.6 Concurrencia

tkinter no admite cambios en la ventana desde otros hilos. Todo trabajo largo (análisis, guardado, vista previa,
carga del modelo de nombres, búsqueda de versiones, borrado de temporales viejos) se lanza en hilos `daemon`. Los
hilos se comunican con la ventana solo mediante `App.cola` (`queue.Queue`), que `App._revisar_cola` vacía cada
120 ms. Mientras hay trabajo, los botones principales se desactivan (`App._ocupado`), así que nunca hay dos
pasadas a la vez sobre el mismo `Anonimizador`. La vista previa usa una copia superficial del anonimizador para no
alterar los contadores de la revisión.

## 2.7 Datos persistentes

```mermaid
flowchart LR
    subgraph Perfil["%APPDATA%\Anonimizador (o «datos» en la portable)"]
        CFG[config.json<br/>ajustes y listas]
        CLV[claves/clave_*.json<br/>dato real ↔ sustitución]
        LOG[anonimizador.log<br/>errores]
    end
    subgraph Destino[Carpeta elegida o «Anonimizados»]
        OUT[*_anonimizado.*]
        REP[INFORME_anonimizacion_*.pdf]
    end
    TMP[("Temporal de Windows<br/>anonimizador_*<br/>se borra al cerrar")]
```

Las claves contienen los datos reales y por eso se guardan en el perfil del usuario y no junto a los documentos,
que son los que se suben a la IA.

## 2.8 Decisiones de diseño

Las decisiones importantes, con sus alternativas y motivos, están en
[06-decisiones.md](06-decisiones.md).
