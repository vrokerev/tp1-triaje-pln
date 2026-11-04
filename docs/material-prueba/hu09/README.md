# Material ficticio de demostración HU-09

Estos archivos contienen texto original de prueba. No son noticias verificadas, no contienen datos personales ni resultados de PLN. Se utilizan desde Nuevo análisis → Archivo / imagen.

| Archivo | Resultado esperado en Windows local verificado |
|---|---|
| `prueba-texto.pdf` | PDF seleccionable; READY |
| `prueba-parrafos-tabla.docx` | Párrafos y tabla; READY |
| `prueba-texto.jpg` | OCR offline de imagen; READY, puede contener errores de transcripción |
| `prueba-texto.png` | OCR offline de imagen; READY, revisar texto |
| `prueba-sin-texto.pdf` | Figura geométrica sin texto seleccionable; NO_TEXT |
| `prueba-escaneado.pdf` | Imagen dentro de PDF; NO_TEXT para extracción seleccionable, no implica página vacía |
| `prueba-imagen-sin-texto.png` | Imagen blanca; OCR real NO_TEXT |
| `prueba-incompatible.txt` | Tipo no permitido; rechazo antes de almacenamiento |

Los archivos ya están preparados; no hay que regenerarlos para la exposición. El PDF escaneado no utiliza OCR PDF en esta entrega. Las imágenes usan el motor OCR instalado en Windows. Si el motor no existe en otro entorno, se guarda el archivo válido con FAILED y un mensaje honesto; no se suplanta el OCR con una transcripción.

Regeneración opcional en un entorno de autoría local separado (Windows con Arial):

```powershell
python -m venv .venv-material
.\.venv-material\Scripts\python.exe -m pip install -r scripts/requirements-material.txt
.\.venv-material\Scripts\python.exe scripts/generate-hu09-samples.py
```

La carpeta `.venv-material/` debe permanecer fuera de Git. Regenerar crea nuevos binarios y puede cambiar sus hashes; vuelva a ejecutar las pruebas y comprobaciones de demostración. Durante esta entrega se generaron con las dependencias de autoría incluidas en el entorno de Codex. DOCX renderizado mediante Word instalado y PDFs mediante PDFium; capturas revisadas fuera de esta carpeta.
