import pdfplumber
import json
import os
import re
import unicodedata

# Version del parser. Se guarda en el cache: si cambia, el cache viejo se ignora
# y se vuelve a extraer el PDF (invalida caches de versiones anteriores).
PARSE_VERSION = 2


def _normalizar(texto: str) -> str:
    """Quita tildes y pasa a minusculas para comparaciones flexibles."""
    texto = texto.lower()
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return texto


def _parse_precio(texto: str) -> float | None:
    """Convierte un precio del PDF a float.

    Soporta formato US (``1,234.56``), formato ES (``1.234,56``) y enteros.
    El separador decimal es el ultimo que aparece; el otro es de miles.
    """
    if not texto:
        return None
    s = texto.strip().replace(' ', '')
    s = s.replace('U$', '').replace('$', '').replace('B/.', '')
    if not s or not s[0].isdigit():
        return None

    dots = s.count('.')
    commas = s.count(',')

    if dots and commas:
        if s.rfind('.') > s.rfind(','):
            s = s.replace(',', '')
        else:
            s = s.replace('.', '').replace(',', '.')
    elif commas:
        parts = s.split(',')
        # "1,234" -> miles; "12,50" -> decimal.
        if len(parts) == 2 and len(parts[1]) == 3 and 1 <= len(parts[0]) <= 3:
            s = s.replace(',', '')
        else:
            s = s.replace(',', '.')
    elif dots > 1:
        # "1.234.567" -> miles.
        s = s.replace('.', '')

    try:
        return float(s)
    except ValueError:
        return None


class PDFEngine:
    def __init__(self):
        self.items = []
        self.pdf_path = None
        self.cache_path = None

    def load_pdf(self, pdf_path: str, progress_callback=None) -> bool:
        self.pdf_path = pdf_path
        self.cache_path = pdf_path.replace(".pdf", "_cache.json")

        if self._cache_is_valid():
            try:
                with open(self.cache_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.items = data["items"]
                if progress_callback:
                    progress_callback(f"Cache cargado — {len(self.items)} items", 1.0)
                return True
            except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
                print(f"[PDFEngine] Cache invalido, se re-extrae: {exc}")

        return self._extract_from_pdf(progress_callback)

    def _cache_is_valid(self) -> bool:
        if not self.cache_path or not os.path.exists(self.cache_path):
            return False
        try:
            with open(self.cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return False
            if data.get("version") != PARSE_VERSION:
                return False
            if not isinstance(data.get("items"), list) or not data["items"]:
                return False
            # Invalida si el PDF cambio despues de generar el cache.
            return os.path.getmtime(self.cache_path) >= os.path.getmtime(self.pdf_path)
        except (OSError, json.JSONDecodeError):
            return False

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

            # Descripcion greedy: toma la ultima unidad antes del precio, para
            # no cortar descripciones que contengan tokens como "m" o "gl".
            patron = re.compile(
                r'^(\d{1,4})\s+(.+)\s+(' + UNIDADES_PATRON + r')\s+(\d[\d.,]*\d|\d)\s*$'
            )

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
                            pag_num = int(m.group(1))
                            desc = m.group(2).strip()
                            unidad = m.group(3).strip()
                            precio = _parse_precio(m.group(4))

                            if precio is None or not (0.01 <= precio <= 999999):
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
                    json.dump({
                        "version": PARSE_VERSION,
                        "source": os.path.basename(self.pdf_path),
                        "items": self.items,
                    }, f, ensure_ascii=False, indent=2)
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
