# Documentación de ingeniería del software

Documentación técnica del Anonimizador para quien quiera entenderlo, auditarlo o mantenerlo. Complementa a
[ARQUITECTURA.md](../ARQUITECTURA.md) (cómo funcionan la detección y la sustitución por dentro) y a
[CONTRIBUTING.md](../../CONTRIBUTING.md) (cómo preparar el entorno, probar y compilar).

*English summary: software engineering documentation (requirements, design with diagrams, test plan and
traceability matrix, build and release process, threat model, architecture decision records). Written in Spanish,
like the rest of the project.*

| Documento | Contenido |
|---|---|
| [1. Requisitos](01-requisitos.md) | Alcance, usuarios, casos de uso, requisitos funcionales y no funcionales, restricciones. |
| [2. Diseño](02-diseno.md) | Diagramas de contexto, componentes, clases, secuencia y estados; concurrencia y datos persistentes. |
| [3. Pruebas](03-pruebas.md) | Estrategia, inventario de pruebas, matriz de trazabilidad, medición de precisión y criterios de aceptación. |
| [4. Construcción y versiones](04-construccion-y-versiones.md) | Gestión de la configuración, numeración, compilación, integración continua, publicación e historial. |
| [5. Riesgos y seguridad](05-riesgos-y-seguridad.md) | Activos, modelo de amenazas con medidas y riesgo residual, privacidad desde el diseño, riesgos del proyecto. |
| [6. Decisiones](06-decisiones.md) | Registro de decisiones de diseño (ADR) con alternativas y consecuencias. |

Estos documentos describen la versión 4.7.1. Si cambias el comportamiento del programa, actualiza el documento que
corresponda en el mismo cambio.
