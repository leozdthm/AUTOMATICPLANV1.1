"""
debug_pdf.py — Muestra el texto plano que lee pdfplumber pagina por pagina.
Uso: python debug_pdf.py "ruta\al\archivo.pdf"
"""
import sys
import pdfplumber

if len(sys.argv) < 2:
    print("Uso: python debug_pdf.py ruta/al/archivo.pdf")
    sys.exit(1)

PDF_PATH = sys.argv[1]
PAGINAS = 8  # primeras 8 paginas

print(f"Analizando: {PDF_PATH}")
print("=" * 60)

with pdfplumber.open(PDF_PATH) as pdf:
    print(f"Total de paginas: {len(pdf.pages)}")
    for i in range(min(PAGINAS, len(pdf.pages))):
        page = pdf.pages[i]
        texto = page.extract_text(x_tolerance=3, y_tolerance=3)
        print(f"\n--- PAGINA {i+1} ---")
        if texto:
            for linea in texto.split('\n')[:20]:  # primeras 20 lineas
                print(f"  {repr(linea)}")
        else:
            print("  (sin texto)")

print("\n" + "=" * 60)
print("Busca lineas con formato: numero  descripcion  unidad  precio")
print("Ejemplo esperado: '45  Excavacion comun  m3  3.72'")
