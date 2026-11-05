# Plan previo HU-15

Fuente íntegra: `Contexto/HU_TP1_30_Historias_Usuario.docx`, **Visualización de score de priorización**. Sprint 2, Alta, 3 SP, Resultado/Bandeja. Rol Verificador. «Como verificador, quiero consultar el score de priorización de un análisis, para ordenar mi atención sin confundir el valor con la probabilidad de falsedad.»

Línea base: `31f76ec`, árbol inicialmente limpio. Docker/PostgreSQL/Azurite/API/Vite y demo controlada activos, reutilizados. Batería anterior de 762 en ejecución antes de programar. Firmas privadas capturadas de 15 casos principales/ocho archivos, cuatro cuentas/configuración y 18 casos de demo. Se archivaron 188 evidencias originales del commit en `evidencias/baseline-hu14`, sin reescribir su historia. No se modifica Contexto.

| Criterio original | Implementación prevista | Prueba | Evidencia |
|---|---|---|---|
| CA01 El resultado muestra el score como valor entre 0 y 100 cuando existe una respuesta válida. | Componente compartido «Puntaje de priorización», número exacto «N de 100», escala textual y disponibilidad desde API | 0, 1, 75, 99, 100 y valores intermedios; PostgreSQL y UI real | XML backend/frontend/Chromium y capturas |
| CA02 El score visualizado coincide con el valor normalizado y almacenado por el backend. | Proyección de lectura desde Analysis, política HU-14 VALID/PERSISTED; mismo campo en Resultado, detalle y fila individual | Nueva conexión DB, recargas, HIGH/score bajo y LOW/score alto sin recálculo | Comparación API/DB/vistas, hashes e identidad |
| CA03 La interfaz aclara que el score indica priorización y no porcentaje de falsedad ni certeza factual. | Explicación de atención periodística y revisión humana, sin símbolo porcentual ni calibración inventada | Texto visible/lector, teclado, contraste, cinco anchos | Capturas reales y comprobaciones accesibles |
| CA04 No se presenta un score numérico definitivo cuando falta un resultado validado. | Puntaje nulo y disponibilidad falsa para no elegibles; ausencia no equivale a cero | PENDING, REQUESTED/RUNNING, raw sin normalizar, INVALID, ERROR, FAILED/INTERRUPTED; sin default | PostgreSQL/FastAPI, React y Chromium |

Gherkin original:

1. **Score válido:** DADO existe un análisis validado con score 75; CUANDO consulto su resultado; ENTONCES se muestra el valor 75 con una explicación de su significado de priorización.
2. **Resultado pendiente:** DADO un análisis sigue en procesamiento; CUANDO abro su vista de resultados; ENTONCES no se presenta un score final inexistente.
3. **Consistencia del dato:** DADO un análisis validado aparece en dos vistas; CUANDO consulto el score en ambas; ENTONCES el valor mostrado es coherente con el registro del análisis.

Decisiones: ampliar mínimamente los DTO existentes con `score_available`, `priority_score` nullable y `score_message`. Reutilizar elegibilidad de prioridad HU-14, comprobar entero estricto/rango, sin modificar su algoritmo ni el normalizador HU-13. Cero se muestra explícitamente. Sin tablas/migraciones/dependencias nuevas, sin barra o indicador de certeza; número destacado y escala textual bastan. Las tres vistas comparten un componente, sin nuevas llamadas API. La consulta individual real permite la consistencia; no se implementa listado HU-19 ni ordenamiento/filtros.

La inspección técnica HU-13 conserva su score, raw, indicadores/modelo/prompt. Los GET no invocan proveedores ni escriben resultados. Sesión, rol, ambas relaciones de propiedad, UUID/código y no-store siguen vigentes. Las pruebas anteriores del DTO se ajustarán únicamente a su ampliación autorizada, conservando exclusión de raw/explicación/indicadores en la referencia por código.

Demostración: reutilizar los cinco casos HU-14 existentes **solo mediante GET**, sin ejecutar `/run` ni `/normalize`. Extremos y score 75 se prueban con fixtures HTTP controlados en esquemas efímeros; no se consumen solicitudes de la demo persistente. Preservar los 18 casos y usuarios mediante firmas previas. HU-06/HU-09/HU-12 permanecen PARCIALES. El informe global distinguirá 12 completas y tres parciales si HU-15 satisface todos sus criterios. No avanzar a HU-16 ni ejecutar cloud.

Hallazgo en la línea base: E2E HU-12 consultaba la API inmediatamente después del clic de logout, antes de finalizar el POST. Se conserva el XML inicial en `hu15-baseline-logout-race.xml` y se sincroniza el test con respuesta 204 y formulario de login antes de comprobar 401. Se repite la suite afectada y se completa la línea base antes de programar HU-15; no se modifica autenticación ni se oculta el rechazo esperado.
