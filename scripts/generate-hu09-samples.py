"""Generate original, explicitly fictional technical fixtures; use bundled authoring Python."""

from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen.canvas import Canvas

folder = Path(__file__).resolve().parents[1] / "docs/material-prueba/hu09"
folder.mkdir(parents=True, exist_ok=True)
title = "MATERIAL DE PRUEBA HU09"
body = "Contenido ficticio original para probar adjuntos. No es una noticia verificada."
canvas = Canvas(str(folder / "prueba-texto.pdf"), pagesize=(595, 842))
canvas.setTitle("Material de prueba HU09")
canvas.setFont("Helvetica-Bold", 20)
canvas.drawString(55, 775, title)
canvas.setFont("Helvetica", 12)
canvas.drawString(55, 735, "Contenido ficticio original para probar adjuntos.")
canvas.drawString(
    55, 710, "No es una noticia verificada. No contiene datos personales."
)
canvas.drawString(55, 685, "El caso debe quedar pendiente de PLN.")
canvas.showPage()
canvas.save()
canvas = Canvas(str(folder / "prueba-sin-texto.pdf"), pagesize=(595, 842))
canvas.rect(55, 600, 200, 120, fill=0)
canvas.showPage()
canvas.save()
doc = Document()
for border in doc.styles.element.xpath(".//w:pBdr"):
    border.getparent().remove(border)
section = doc.sections[0]
section.top_margin = section.bottom_margin = Inches(0.8)
style = doc.styles["Normal"]
style.font.name, style.font.size = "Arial", Pt(11)
for name in ["Title", "Heading 1"]:
    doc.styles[name].font.color.rgb = RGBColor(0, 0, 0)
doc.add_paragraph("Material de prueba HU09", "Title")
doc.add_paragraph(body)
doc.add_paragraph(
    "Este documento demuestra extracción de párrafos y tablas. No contiene datos personales ni resultados de PLN."
)
table = doc.add_table(rows=1, cols=2)
table.style = "Table Grid"
for row in table.rows:
    for cell in row.cells:
        cell.vertical_alignment = 1
table.rows[0].cells[0].text, table.rows[0].cells[1].text = "Campo", "Valor de prueba"
for left, right in [("Origen", "Documento ficticio"), ("Estado esperado", "PENDING")]:
    cells = table.add_row().cells
    cells[0].text, cells[1].text = left, right
for index, row in enumerate(table.rows):
    for cell in row.cells:
        props = cell._tc.get_or_add_tcPr()
        borders = OxmlElement("w:tcBorders")
        for edge in ["top", "left", "bottom", "right"]:
            node = OxmlElement("w:" + edge)
            node.set(qn("w:val"), "single")
            node.set(qn("w:sz"), "4")
            node.set(qn("w:color"), "D9D9D9")
            borders.append(node)
        props.append(borders)
        if index == 0:
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), "E7E6E6")
            props.append(shade)
doc.save(folder / "prueba-parrafos-tabla.docx")
image = Image.new("RGB", (1400, 500), "white")
draw = ImageDraw.Draw(image)
font_path = Path("C:/Windows/Fonts/arial.ttf")
font = ImageFont.truetype(str(font_path), 46)
draw.multiline_text(
    (60, 65),
    title
    + "\nTexto ficticio para recuperar mediante OCR.\nNo es una noticia verificada.\nCaso pendiente de PLN.",
    font=font,
    fill="black",
    spacing=24,
)
image.save(folder / "prueba-texto.png")
image.save(folder / "prueba-texto.jpg", quality=95)
Image.new("RGB", (600, 300), "white").save(folder / "prueba-imagen-sin-texto.png")
canvas = Canvas(str(folder / "prueba-escaneado.pdf"), pagesize=(595, 842))
canvas.drawImage(str(folder / "prueba-texto.png"), 45, 550, width=505, height=180)
canvas.showPage()
canvas.save()
(folder / "prueba-incompatible.txt").write_text(
    "MATERIAL FICTICIO HU09. TXT no admitido.", encoding="utf-8"
)
print("Material ficticio HU09 generado, sin datos privados.")
