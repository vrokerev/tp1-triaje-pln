# Informe de auditoría TP1 Triage v8

## Resumen ejecutivo

La implementación v8 conserva el contrato estricto y corrige el prompt para no solicitar ni devolver campos de contexto. La respuesta histórica con cuatro campos adicionales sigue siendo inválida, incluso cuando esos campos son `null`.

La suite backend completa actual pasó: **611 pruebas, 611 aprobadas, 2 advertencias**. La suite frontend pasó: **177 pruebas, 177 aprobadas**, y el build de producción pasó. No se realizaron inferencias reales ni se modificó el presupuesto.

La auditoría también identifica una limitación conceptual: el contrato actual expresa una única prioridad que puede mezclar urgencia de revisión, relevancia periodística y riesgo de desinformación. La plantilla v8 reduce esa ambigüedad, pero no la elimina estructuralmente porque no se autorizó cambiar el modelo de datos.

## Archivos revisados

Se revisaron el prompt, normalización, contrato Pydantic, presentación de prioridad, servicio de inferencia, proveedor Foundry, configuración, pruebas de contrato, pruebas de inferencia y componentes frontend relacionados.

Cambios propios de esta auditoría:

| Archivo | Cambio |
|---|---|
| `backend/app/inference/prompt.py` | Versionado a `tp1-triage-v8`; separación explícita entre desinformación e incidentes; prohibición de campos de contexto |
| `backend/app/inference/normalization_service.py` | La política de revisión humana incluye v8 |
| `backend/tests/test_response_contract.py` | Caso exacto de campos adicionales `null` y prueba de alcance semántico |
| `backend/tests/test_prompt_v2.py` | Expectativa de versión actualizada |
| `backend/tests/test_admin.py` | Expectativa actualizada para eventos de login auditados |
| `frontend/src/AdminOperationalPanel.tsx` | Protección ante respuestas no conformes en dobles de prueba y propagación de errores HTTP |
| `docs/validacion/INFORME_AUDITORIA_TP1_TRIAGE_V8.md` | Este informe |

## Contrato estricto

`Output` e `Indicator` usan `ConfigDict(extra="forbid", strict=True)`. Se mantienen estas reglas:

- `priority_level`: `LOW`, `MEDIUM` o `HIGH`.
- `priority_score`: entero estricto de 0 a 100.
- `indicators`: lista de máximo 20 elementos.
- `indicator_type`: texto de 1 a 100 caracteres.
- `severity`: `LOW`, `MEDIUM` o `HIGH`.
- `evidence_text`: texto de 1 a 4000 caracteres y presente literalmente en el original.
- `explanation`: texto de 1 a 2000 caracteres.
- No se aceptan propiedades adicionales, aunque sean `null`.
- Para v8 se exige explicación con revisión humana.

Las pruebas reproducen la respuesta original y confirman `NORMALIZATION_CONTRACT_INVALID`. Las respuestas inválidas no generan indicadores, prioridad persistida ni resultado automático.

## Análisis conceptual de prioridad

Actualmente la prioridad representa una recomendación de revisión humana. No es un cálculo factual ni una probabilidad de falsedad. Sin embargo, el campo puede recibir `HIGH` por decisión del modelo y el contrato no tiene una dimensión separada para urgencia de emergencia, relevancia periodística o riesgo de desinformación.

La plantilla v8 instruye que una emergencia, accidente o incidente no debe clasificarse como desinformación únicamente por su gravedad. Esa mitigación es textual; no constituye una garantía estructural contra una decisión semánticamente incorrecta del modelo.

### Caso de emergencia

Para el texto «Se ha caído un niño al lago» no debe inventarse una afirmación falsa ni una evidencia de desinformación. Si no existe una afirmación verificable, la salida esperada es una explicación de limitación y `indicators=[]`. Una prioridad alta, si el modelo la devuelve, solo podría interpretarse como urgencia de revisión y no como falsedad.

## Matriz de escenarios

| Escenario | Resultado esperado actual |
|---|---|
| Emergencia sin afirmación verificable | Sin indicadores inventados; prioridad solo como triaje humano, no como falsedad |
| Accidente comunicado neutralmente | No clasificar automáticamente como desinformación |
| Afirmación verificable sin indicios de falsedad | Puede requerir revisión, pero no debe presentarse como falsa |
| Datos contradictorios o sospechosos | Indicadores solo con evidencia literal; revisión humana obligatoria |
| Afirmación potencialmente falsa | Prioridad provisional e indicadores literales, nunca veredicto factual |
| Contenido ambiguo | Explicación de limitación e indicadores vacíos si no existe evidencia pertinente |

## Cobertura de pruebas

Cubierto por pruebas automatizadas:

- Respuesta válida.
- Campos adicionales no nulos.
- Campos adicionales `null`.
- JSON malformado.
- Tipos incorrectos.
- Puntaje fuera de rango.
- Evidencia no contenida en el original.
- Indicadores vacíos.
- Revisión humana obligatoria.
- Estado `FAILED` cuando la normalización falla.
- Ausencia de prioridad persistida para respuestas inválidas.
- Inferencia simulada, reintentos e idempotencia.
- No repetir inferencia al consultar estados.

Cobertura pendiente o mejorable:

- Una prueba de integración observable que simule específicamente una emergencia y compruebe el DTO final sin indicadores inventados.
- Una prueba que compruebe explícitamente que un resultado con `HIGH` no se etiqueta como “falso” en cada pantalla frontend.
- Validación real del comportamiento del deployment Phi-4 con v8.
- Evaluación humana de la calidad semántica de las prioridades.

## Resultados de ejecución

| Comando | Resultado |
|---|---|
| `python -m pytest -c backend/pyproject.toml --basetemp .pytest-tmp-v8-final backend/tests -q` | 611 passed, 2 warnings, 364.59 s |
| Pruebas específicas contrato/prompt/normalización | 135 passed, 1 warning |
| Inferencia simulada y HU-28/HU-29 | 49 passed, 1 warning |
| `npm.cmd test -- --run` | 177 passed |
| `npm.cmd run build` | PASS |
| `python -m ruff check backend/app backend/tests` | PASS |
| `git diff --check` | Sin errores de contenido; solo advertencias de conversión de fin de línea Git |

La primera ejecución completa previa a ajustar una expectativa histórica produjo 607 pasadas y 2 fallos administrativos. El ajuste fue aplicado y la ejecución completa posterior pasó con 611 pruebas.

## Presupuesto e inferencias reales

- Inferencias reales durante esta auditoría: **0**.
- Presupuesto local modificado: **no**.
- Presupuesto reiniciado: **no**.
- Archivo `.local/foundry-real-budget.json`: solo lectura.
- Reservas históricas observadas: 2, ambas para `Phi-4-mini-instruct`.
- No se desactivaron controles ni se invocaron endpoints de procesamiento.

## Defectos y limitaciones

1. La prioridad actual es unidimensional y puede mezclar dimensiones conceptuales distintas.
2. La corrección v8 es una mitigación de prompt, no una garantía de razonamiento semántico.
3. BETO no está integrado.
4. El deployment real aún no ha sido probado con v8.
5. No existe una categoría estructural independiente para `emergency_urgency`, `misinformation_risk` y `factual_verification_status`.

## Recomendación técnica estructural

No se implementa en esta auditoría. Si el equipo autoriza una evolución posterior, debería evaluarse separar el contrato en dimensiones explícitas, por ejemplo:

- `review_priority`: prioridad de trabajo del verificador.
- `misinformation_risk`: riesgo de posible desinformación.
- `emergency_urgency`: urgencia operativa, si el alcance académico la admite.
- `factual_status`: siempre `UNKNOWN` hasta verificación humana o fuente autorizada.

La propuesta requeriría modificar prompt, esquemas Pydantic, columnas o JSON persistido, DTOs, presentación de prioridad, pruebas de migración, frontend y documentación académica. Requiere autorización antes de implementarse.

## Conclusión

- **CORRECTO:** contrato estricto, rechazo de campos extra, validación de tipos/rangos, evidencia literal, revisión humana obligatoria, protección contra resultados inválidos, suite backend actual y suite frontend.
- **PARCIAL:** separación semántica entre emergencia y desinformación mediante prompt v8; la arquitectura sigue teniendo una única prioridad.
- **PENDIENTE:** validación con el deployment real Phi-4, evaluación humana de prioridades y cualquier separación estructural de dimensiones.

La plantilla v8 no se considera validada integralmente frente al deployment real porque esta auditoría no realizó inferencias nuevas, conforme a la restricción indicada.
