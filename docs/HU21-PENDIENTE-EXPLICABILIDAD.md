# HU-21 pendiente — Explicabilidad real del modelo

HU-21 no se implementa en esta ejecución. El backend actual consume Microsoft Foundry mediante un contrato de prioridad, score, indicadores técnicos y explicación textual; no integra BETO, tokenizer, LIME ni pesos de atención.

Para implementarla posteriormente se requiere:

- Incorporar un modelo compatible con explicabilidad real y su tokenizer, identificando versión, idioma y pesos.
- Elegir y documentar LIME o attention weights; las contribuciones deben provenir de una predicción real, no de reglas ni de `evidence_text`.
- Añadir dependencias de inferencia y explicabilidad, con límites de memoria, tiempo y tamaño de texto.
- Definir un contrato backend tipado para fragmento/token, relevancia y posición original, excluyendo tokens especiales y padding.
- Garantizar que el texto resaltado conserve exactamente orden, espacios y puntuación del contenido fuente.
- Definir el comportamiento cuando no existan suficientes tokens interpretables, falle la explicabilidad o la predicción sí sea válida.
- Añadir pruebas de correspondencia, aislamiento entre análisis, errores y regresión sin alterar prioridad, score ni resultado persistido.

No se generan pesos artificiales ni se presenta la explicación textual de HU-16 como explicabilidad del modelo.
