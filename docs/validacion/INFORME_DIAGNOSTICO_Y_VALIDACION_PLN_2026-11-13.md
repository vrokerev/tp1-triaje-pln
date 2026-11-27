# Informe de diagnóstico y validación PLN

## Resumen ejecutivo

El caso `520a6cb9-1a8d-4d9a-8d25-425edfb275c1` recibió una respuesta de Phi-4, pero la normalización la rechazó correctamente. La causa fue la inclusión de cuatro propiedades adicionales (`context_origin`, `context_author`, `context_channel` y `context_reason`) prohibidas por el contrato Pydantic.

La corrección no relaja el contrato. Se versionó la plantilla como `tp1-triage-v8`, se reforzó la instrucción de salida exacta y se aclaró que una emergencia o incidente no equivale a desinformación. No se realizaron nuevas inferencias reales.

## Causa raíz

El registro original contiene:

```text
inference_status = RESPONSE_RECEIVED
normalization_status = INVALID
normalization_error_code = NORMALIZATION_CONTRACT_INVALID
request_status = FAILED
model_name = Phi-4-mini-instruct
prompt_version = tp1-triage-v7
```

La salida contenía los cuatro campos contractuales requeridos, pero también cuatro campos de contexto con valor `null`. `Output` e `Indicator` usan `ConfigDict(extra="forbid", strict=True)`, por lo que la respuesta fue rechazada. Los campos de prioridad, score, indicador, severidad, evidencia y explicación no eran la causa del rechazo.

## Cambios realizados

| Archivo | Cambio | Razón |
|---|---|---|
| `backend/app/inference/prompt.py` | Nueva versión `tp1-triage-v8`; instrucciones contra campos extra y contra confundir incidentes con desinformación | Alinear prompt y contrato sin aceptar propiedades adicionales |
| `backend/app/inference/normalization_service.py` | `tp1-triage-v8` incluido en la política de revisión humana | Mantener la obligación de revisión para la nueva plantilla |
| `backend/tests/test_response_contract.py` | Caso exacto con los cuatro campos extra en `null`; prueba de alcance de v8 | Evitar regresión del caso original y probar la separación semántica |
| `backend/tests/test_prompt_v2.py` | Actualización de versión esperada | Reflejar la versionación explícita |
| `backend/tests/test_hu28_hu29.py` | Corrección de soporte de prueba local | Mantener lint y regresión administrativa |

## Contrato final

La salida aceptada contiene exactamente:

```text
priority_level: LOW | MEDIUM | HIGH
priority_score: entero estricto entre 0 y 100
indicators: lista de hasta 20 indicadores
indicators[].indicator_type: texto de 1 a 100 caracteres
indicators[].severity: LOW | MEDIUM | HIGH
indicators[].evidence_text: evidencia literal de 1 a 4000 caracteres
explanation: texto de 1 a 2000 caracteres
```

No se aceptan propiedades adicionales, aunque su valor sea `null`. Tampoco se aceptan conversiones automáticas de tipos, JSON malformado, evidencia que no aparezca en el texto original ni explicaciones que incumplan la revisión humana.

## Alineación académica

La integración vigente usa Microsoft Foundry con `Phi-4-mini-instruct`. La configuración no integra BETO. `docs/HU21-PENDIENTE-EXPLICABILIDAD.md` documenta que BETO, tokenizer, LIME y pesos de atención no están implementados.

La plantilla v8 define que la prioridad representa urgencia de revisión y riesgo de posible desinformación, no gravedad general ni veracidad factual. Para emergencias, accidentes, denuncias o incidentes sin afirmación verificable, se instruye no inventar clasificación ni evidencia y usar `indicators=[]` cuando corresponda.

## Pruebas ejecutadas

| Comando o grupo | Resultado |
|---|---|
| `test_response_contract.py`, `test_prompt_v2.py`, `test_normalization.py` | 135 passed |
| `test_inference.py`, `test_hu28_hu29.py` | 49 passed |
| Ruff backend | PASS |
| Prueba exacta de cuatro campos extra nulos | PASS: `NORMALIZATION_CONTRACT_INVALID` |
| Inferencias reales nuevas | 0 |

El estado previo registrado del presupuesto local contiene dos reservas históricas de Phi-4. No se reinició ni modificó `.local/foundry-real-budget.json`.

## Barreras de seguridad verificadas

- `RESPONSE_RECEIVED` no equivale a respuesta válida.
- `INVALID` produce `FAILED` y conserva la respuesta técnica original.
- La prioridad solo está disponible con `normalization_status=VALID`, `request_status=PERSISTED` y campos persistidos válidos.
- Una respuesta inválida no crea indicadores ni resultado automático.
- Recargar o consultar el caso no ejecuta inferencias.
- La evidencia debe coincidir literalmente con el contenido registrado.

## Validación integral pendiente

No se realizaron aún pruebas reales con noticias ni llamadas adicionales de Foundry. Por tanto, quedan pendientes:

- Confirmar con una llamada real que el deployment produzca exclusivamente el contrato v8.
- Ejecutar el conjunto autorizado de noticias representativas.
- Completar la validación API extremo a extremo con el nuevo prompt.
- Ejecutar la suite completa backend y frontend después de la versionación, si se requiere una evidencia integral nueva.

No se declara resuelto integralmente el procesamiento hasta completar esas verificaciones.

## Recomendaciones

1. Usar `json_schema` solo si el deployment y el modelo lo soportan realmente, sin eliminar la validación local.
2. Mantener `extra="forbid"`.
3. Registrar por cada prueba real el caso, prompt, modelo, respuesta original, normalización, estados y consumo.
4. No interpretar prioridad alta como falsedad.
5. Definir por separado la futura integración BETO y su mecanismo de explicabilidad antes de cambiar la arquitectura.
