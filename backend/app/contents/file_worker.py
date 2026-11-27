"""Untrusted parser entry point. Always launched in a memory/time bounded child."""

import io
import json
import logging
import os
import subprocess
import sys
import warnings
import zipfile
from pathlib import Path, PurePosixPath

from defusedxml import ElementTree as XML
from PIL import Image
from pypdf import PdfReader

MAX_TEXT = 100_000
MAX_EXPANDED = 20 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 4_000_000
warnings.simplefilter("error", Image.DecompressionBombWarning)
logging.disable(logging.CRITICAL)


class Rejected(Exception):
    pass


def pdf_text(data):
    import pypdf.filters

    pypdf.filters.ZLIB_MAX_OUTPUT_LENGTH = MAX_EXPANDED
    reader = PdfReader(io.BytesIO(data), strict=True)
    if reader.is_encrypted:
        return "FAILED", "PDF cifrado: no se recuperó texto. No se ejecutó PLN.", None
    from pypdf.generic import DictionaryObject, IndirectObject

    visited = set()

    def inspect(obj, depth=0):
        if depth > 80 or len(visited) > 20000:
            raise Rejected("PDF demasiado complejo para procesarlo de forma segura.")
        if isinstance(obj, IndirectObject):
            key = (obj.idnum, obj.generation)
            if key in visited:
                return
            visited.add(key)
            obj = obj.get_object()
        if isinstance(obj, DictionaryObject):
            if any(
                key in obj
                for key in [
                    "/JS",
                    "/JavaScript",
                    "/OpenAction",
                    "/AA",
                    "/Launch",
                    "/EmbeddedFiles",
                    "/RichMedia",
                    "/XFA",
                ]
            ):
                raise Rejected("PDF rechazado por contenido activo o adjuntos internos.")
            if str(obj.get("/S")) in {
                "/JavaScript",
                "/Launch",
                "/SubmitForm",
                "/ImportData",
                "/GoToR",
            }:
                raise Rejected("PDF rechazado por acciones activas.")
            for value in obj.values():
                inspect(value, depth + 1)
        elif isinstance(obj, (list, tuple)):
            for value in obj:
                inspect(value, depth + 1)

    inspect(reader.trailer)
    if len(reader.pages) > 50:
        raise Rejected("El PDF supera el límite de 50 páginas.")
    texts = []
    expanded = 0
    for page in reader.pages:
        stream = page.get_contents()
        expanded += len(stream.get_data()) if stream else 0
        if expanded > MAX_EXPANDED:
            raise Rejected("El PDF supera el límite de datos expandidos.")
        texts.append(page.extract_text() or "")
        if sum(map(len, texts)) > MAX_TEXT:
            return (
                "FAILED",
                "El texto supera 100 000 caracteres; el archivo se conserva sin texto extraído.",
                None,
            )
    return finish(
        "\n".join(texts),
        "PDF sin texto seleccionable. Puede ser escaneado; no se realizó OCR del PDF.",
    )


def docx_text(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        names = [item.filename for item in infos]
        if len(infos) > 500 or len(set(names)) != len(names):
            raise Rejected("DOCX rechazado por estructura ZIP excesiva o duplicada.")
        if not {"[Content_Types].xml", "word/document.xml", "_rels/.rels"}.issubset(names):
            raise Rejected("El archivo no tiene estructura DOCX válida.")
        expanded = 0
        documents = {}
        for item in infos:
            path = PurePosixPath(item.filename)
            if (
                path.is_absolute()
                or ".." in path.parts
                or "\\" in item.filename
                or item.flag_bits & 1
            ):
                raise Rejected("DOCX rechazado por rutas o cifrado no admitidos.")
            if (
                item.file_size > 8 * 1024 * 1024
                or item.file_size > max(1, item.compress_size) * 100
            ):
                raise Rejected("DOCX rechazado por expansión excesiva.")
            expanded += item.file_size
            if expanded > MAX_EXPANDED:
                raise Rejected("El DOCX supera 20 MiB expandidos.")
            lowered = item.filename.lower()
            if any(
                word in lowered for word in ["vbaproject", "embeddings/", "activex/", "customui/"]
            ):
                raise Rejected("DOCX rechazado por macros u objetos activos.")
            if lowered.endswith((".xml", ".rels")):
                content = archive.read(item)
                root = XML.fromstring(
                    content, forbid_dtd=True, forbid_entities=True, forbid_external=True
                )
                if len(list(root.iter())) > 100000:
                    raise Rejected("DOCX demasiado complejo.")
                if any(node.attrib.get("TargetMode") == "External" for node in root.iter()):
                    raise Rejected("DOCX rechazado por relaciones externas.")
                documents[item.filename] = root
        types = documents["[Content_Types].xml"]
        expected = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
        )
        if not any(
            node.attrib.get("PartName") == "/word/document.xml"
            and node.attrib.get("ContentType") == expected
            for node in types.iter()
        ):
            raise Rejected("El paquete no es un documento DOCX sin macros.")
        root = documents["word/document.xml"]
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        if any(
            node.tag in {ns + "instrText", ns + "fldSimple", ns + "altChunk"}
            for node in root.iter()
        ):
            raise Rejected("DOCX rechazado por campos ejecutables o contenido vinculado.")
        texts = []
        for paragraph in root.iter(ns + "p"):
            parts = []
            for node in paragraph.iter():
                if node.tag == ns + "t":
                    parts.append(node.text or "")
                elif node.tag in {ns + "tab", ns + "br", ns + "cr"}:
                    parts.append("\n" if node.tag != ns + "tab" else "\t")
            texts.append("".join(parts))
        return finish("\n".join(texts), "DOCX válido sin texto recuperable en párrafos o tablas.")


def finish(text, empty_message):
    text = text.strip()
    if "\x00" in text:
        raise Rejected("El archivo contiene texto inválido.")
    if len(text) > MAX_TEXT:
        return (
            "FAILED",
            "El texto supera 100 000 caracteres; no se entrega una extracción parcial.",
            None,
        )
    if not text:
        return "NO_TEXT", empty_message, None
    return "READY", "Texto recuperado. Revíselo; no se ejecutó PLN.", text


def image_text(data, extension, path):
    expected = "PNG" if extension == ".png" else "JPEG"
    with Image.open(io.BytesIO(data)) as image:
        if (
            image.format != expected
            or image.width * image.height > 4_000_000
            or max(image.size) > 4000
        ):
            raise Rejected(
                "Imagen incompatible o superior a 4 millones de píxeles / 4000 px por lado."
            )
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        if getattr(image, "n_frames", 1) != 1:
            raise Rejected("No se admiten imágenes animadas.")
        image.load()
        # Strip metadata before OCR; original remains unchanged in private object storage.
        normalized = path.with_suffix(".ocr.png")
        image.convert("RGB").save(normalized)
    if os.name != "nt":
        return (
            "FAILED",
            "Imagen validada; el motor OCR de Windows no está disponible en este entorno.",
            None,
        )
    script = Path(__file__).with_name("windows_ocr.ps1")
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
        ],
        input=str(normalized).encode("utf-8"),
        capture_output=True,
        timeout=10,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode:
        return "FAILED", "Imagen validada; OCR no disponible o fallido. No se inventó texto.", None
    return finish(
        result.stdout.decode("utf-8-sig"),
        "OCR ejecutado: no se encontró texto utilizable en la imagen.",
    )


def process(path, extension):
    data = path.read_bytes()
    mimes = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
    }
    if extension not in mimes:
        raise Rejected("Tipos permitidos: PDF, DOCX, JPG/JPEG y PNG.")
    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise Rejected("La firma no corresponde a PDF.")
        state, message, text = pdf_text(data)
    elif extension == ".docx":
        if not data.startswith(b"PK\x03\x04"):
            raise Rejected("La firma no corresponde a DOCX.")
        state, message, text = docx_text(data)
    else:
        state, message, text = image_text(data, extension, path)
    return {"status": state, "message": message, "text": text, "mime_type": mimes[extension]}


if __name__ == "__main__":
    # Parent attaches OS limits before releasing this stdin gate.
    request = json.loads(sys.stdin.buffer.readline(8192))
    try:
        result = process(Path(request["path"]), request["extension"])
    except Rejected as failure:
        result = {"status": "REJECTED", "message": str(failure)}
    except Exception:
        result = {
            "status": "REJECTED",
            "message": "Archivo dañado, inseguro o incompatible con los límites de procesamiento.",
        }
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=True).encode())
