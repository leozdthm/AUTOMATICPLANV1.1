import pdfplumber
import json
import os
import re
import unicodedata


def _normalizar(texto: str) -> str:
    """Quita tildes y pasa a minusculas para comparaciones flexibles."""
    texto = texto.lower()
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto


class PDFEngine:
    def __init__(self):
        self.items = []
        self.pdf_path = None
        self.cache_path = None

    def load_pdf(self, pdf_path: str, progress_callback=None) -> bool:
        self.pdf_path = pdf_path
        self.cache_path = pdf_path.replace(".pdf", "_cache.json")

        if os.path.exists(self.cache_path):
            try:
                with open(self.cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    self.items = data
                    if progress_callback:
                        progress_callback(f"Cache cargado — {len(self.items)} items", 1.0)
                    return True
            except:
                os.remove(self.cache_path)

        return self._extract_from_pdf(progress_callback)

    def _extract_from_pdf(self, progress_callback=None) -> bool:
        try:
            self.items = []
            current_category = "General"

            UNIDADES = [
                'm2', 'm²', 'm3', 'm³', 'mL', 'ml', 'und', 'UND', 'ha',
                'ft', 'gal', 'gl', 'Glb', 'GLB', 'glb', 'c/u', 'yd3',
                'yd²', 'ton', 'jor', 'día', 'dia', 'hr', 'hora', 'mes',
                'pulg', 'pie', 'lt', 'Lt', 'kg', 'lb', 'm'
            ]
            UNIDADES = sorted(UNIDADES, key=len, reverse=True)
            UNIDADES_PATRON = '|'.join(re.escape(u) for u in UNIDADES)

            patron = re.compile(
                r'^(\d{1,4})\s+(.+?)\s+(' + UNIDADES_PATRON + r')\s+([\d]+(?:[.,]\d+)?)\s*$'
            )

            patron_cat = re.compile(r'^([A-ZÁÉÍÓÚÑÜ\s\/\-\.]{6,})$')

            IGNORAR = {
                'REPÚBLICA DE PANAMÁ', 'CONTRALORÍA GENERAL DE LA REPÚBLICA',
                'DIRECCIÓN NACIONAL DE INGENIERÍA', 'BASE DE COSTOS DIRECTOS PARA PROYECTOS - VERSIÓN 002',
                'SALARIOS DE JULIO 2025 A JUNIO 2026', 'P0 - BASE DE DATOS DE COSTOS DIRECTOS',
                'Página Descripción Unidad Costo Unitario', 'Actualizado a:',
                '10 de julio de 2025', 'BASE DE DATOS DE COSTO DE DIRECTO',
                'PROYECTOS DE PANAMÁ Y PANAMÁ OESTE',
            }

            with pdfplumber.open(self.pdf_path) as pdf:
                total = len(pdf.pages)
                MAX_PAGES = 55
                paginas = min(total, MAX_PAGES)

                for i in range(paginas):
                    page = pdf.pages[i]

                    if progress_callback:
                        pct = (i + 1) / paginas
                        progress_callback(f"Pagina {i+1} de {paginas}...", pct)

                    texto = page.extract_text(x_tolerance=3, y_tolerance=3)
                    if not texto:
                        continue

                    for linea in texto.split('\n'):
                        linea = linea.strip()
                        if not linea or linea in IGNORAR:
                            continue

                        m = patron.match(linea)
                        if m:
                            pag_num  = int(m.group(1))
                            desc     = m.group(2).strip()
                            unidad   = m.group(3).strip()
                            precio_s = m.group(4).replace(',', '.')

                            try:
                                precio = float(precio_s)
                            except ValueError:
                                continue

                            if not (0.01 <= precio <= 999999):
                                continue

                            self.items.append({
                                "description":   desc,
                                "unit":          unidad,
                                "unit_cost":     precio,
                                "unit_cost_pdf": precio,
                                "quantity":      1.0,
                                "category":      current_category,
                                "page":          pag_num,
                            })
                        else:
                            if linea.isupper() and len(linea) > 4 and not linea[0].isdigit():
                                current_category = linea.title()

            print(f"[PDFEngine] Extraccion completa: {len(self.items)} items")

            if self.items:
                with open(self.cache_path, 'w', encoding='utf-8') as f:
                    json.dump(self.items, f, ensure_ascii=False, indent=2)
                if progress_callback:
                    progress_callback(f"Listo — {len(self.items)} items cargados", 1.0)
            else:
                if progress_callback:
                    progress_callback("0 items — contacta soporte", 1.0)

            return True

        except Exception as e:
            print(f"[PDFEngine] Error critico: {e}")
            if progress_callback:
                progress_callback(f"Error: {e}", 1.0)
            return False

    def search(self, query: str, limit: int = 8) -> list:
        if not self.items or not query.strip():
            return []
        # Coincidencia por palabras, ignorando tildes/mayusculas:
        # todas las palabras del query deben aparecer en la descripcion.
        palabras = [p for p in _normalizar(query).split() if p]
        if not palabras:
            return []

        resultados = []
        for item in self.items:
            desc_norm = _normalizar(item["description"])
            if all(p in desc_norm for p in palabras):
                resultados.append(item)

        return resultados[:limit]

    def search_best(self, query: str):
        """Retorna el mejor match unico para una busqueda (usado por templates)."""
        results = self.search(query, limit=1)
        return results[0] if results else None

    def get_categories(self) -> list:
        return sorted(set(i.get("category", "General") for i in self.items))

    def get_by_category(self, category: str) -> list:
        return [i for i in self.items if i.get("category") == category]

    def is_loaded(self) -> bool:
        return len(self.items) > 0
