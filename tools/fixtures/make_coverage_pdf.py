"""Genera el PDF sintetico usado por tools/test_pdf_coverage.py.

No requiere dependencias externas: arma un PDF 1.4 minimo con Helvetica.
Las descripciones y precios son inventados y solo existen para probar el
parser y la cobertura; no son precios del cliente.

Uso:
    .\\.venv\\Scripts\\python.exe tools\\fixtures\\make_coverage_pdf.py
"""

from pathlib import Path

OUTPUT = Path(__file__).with_name("coverage_sample.pdf")

# (page_code, descripcion, unidad, precio tal como aparece en el PDF)
ROWS = [
    (1, "LIMPIEZA MANUAL DE TERRENO PARA REPLANTEO", "m2", "1,234.56"),
    (2, "LIMPIEZA Y DESARRAIGUE", "m2", "1.234,56"),
    (3, "EXCAVACION COMUN CON RETROEXCAVADORA", "m3", "45"),
    (4, "RELLENO COMPACTADO CON MATERIAL SELECTO", "m3", "23.50"),
    (5, "REPLANTEO Y DEMARCACION", "m", "12.75"),
    (6, "EXCAVACION MANUAL", "m3", "35"),
    (7, "SUBBASE GRANULAR", "m3", "2,500.00"),
    (8, "CONCRETO DE 3000 psi (HECHO EN SITIO)", "m3", "185.40"),
    (9, "REPLANTEO TOPOGRAFICO CON ESTACION TOTAL", "m", "9.99"),
    (10, "LIMPIEZA DE TERRENO AGRICOLA", "m2", "3.25"),
    (11, "ACERO DE REFUERZO", "kg", "1.85"),
    (12, "FORMALETA DE PLYWOOD REGULAR", "m2", "22.00"),
    (13, 'MURO DE BLOQUES DE CEMENTO DE 6"', "m2", "38.90"),
    (14, "REPELLO DE PAREDES INTERIORES Y EXTERIORES", "m2", "17.40"),
    (15, "PINTURA LATEX INTERIOR", "m2", "8.75"),
    (16, "PISO DE CERAMICA", "m2", "27.60"),
    (17, "CIELO RASO DE TABLA YESO", "m2", "19.30"),
    (18, "EXCAVACION COMUN CON RETROEXCAVADORA EN ROCA", "m3", "78.00"),
    (19, "TRANSPORTE DE MATERIAL GRANULAR", "m3", "1,050.00"),
    (20, "CONCRETO DE 3000 psi PREMEZCLADO", "m3", "210.25"),
]


def _escape_pdf(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _content_stream() -> bytes:
    lines = ["BT", "/F1 9 Tf", "11 TL", "1 0 0 1 36 756 Tm"]
    for page, desc, unit, price in ROWS:
        text = f"{page} {desc} {unit} {price}"
        lines.append(f"({_escape_pdf(text)}) Tj")
        lines.append("T*")
    lines.append("ET")
    return "\n".join(lines).encode("latin-1")


def _build_pdf() -> bytes:
    stream = _content_stream()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n"
        + stream + b"\nendstream",
    ]

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(body)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def main() -> None:
    OUTPUT.write_bytes(_build_pdf())
    print(f"Generado: {OUTPUT} ({len(ROWS)} filas)")


if __name__ == "__main__":
    main()
