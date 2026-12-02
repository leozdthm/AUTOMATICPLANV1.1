"""Cobertura de precios del PDF contra los items plantilla de una seccion.

Funciones puras: reciben la lista de items ya extraidos por ``PDFEngine`` y no
tocan UI, archivos ni red. No se usa ``search_best`` porque exige que todas las
palabras del hint esten presentes y, por diseno, oculta los falsos positivos.
Aqui todo candidato con al menos una palabra en comun se devuelve, y la
confianza se expresa con ``match_score``.
"""

import re
from difflib import SequenceMatcher

from core.pdf_engine import _normalizar
from core.templates import TEMPLATES

# Un match por debajo de este umbral es debil: existe, pero debe revisarse.
MATCH_SCORE_THRESHOLD = 0.75

_STOPWORDS = {
    "a", "al", "con", "de", "del", "el", "en", "la", "las", "lo", "los",
    "para", "por", "un", "una", "unas", "unos", "y",
}


def _tokens(texto: str) -> list:
    """Palabras significativas, sin tildes, mayusculas ni stopwords."""
    normalizado = _normalizar(texto or "")
    return [
        token for token in re.findall(r"[a-z0-9]+", normalizado)
        if token not in _STOPWORDS
    ]


def score_match(search_hint: str, description: str) -> float:
    """Confianza de 0 a 1 entre un hint de plantilla y una descripcion del PDF.

    Combina cobertura de palabras (70 %) y similitud de secuencia (30 %), con
    un bonus si el hint completo aparece como frase. Un candidato con solo una
    palabra en comun obtiene un score bajo, pero no se descarta.
    """
    hint_tokens = _tokens(search_hint)
    desc_tokens = _tokens(description)
    if not hint_tokens or not desc_tokens:
        return 0.0

    desc_set = set(desc_tokens)
    presentes = sum(1 for token in hint_tokens if token in desc_set)
    if presentes == 0:
        return 0.0

    cobertura = presentes / len(hint_tokens)
    secuencia = SequenceMatcher(
        None, hint_tokens, desc_tokens, autojunk=False
    ).ratio()
    score = 0.7 * cobertura + 0.3 * secuencia

    hint_frase = " ".join(hint_tokens)
    desc_frase = " ".join(desc_tokens)
    if hint_frase and hint_frase in desc_frase:
        score += 0.1

    return round(min(score, 1.0), 4)


def _sin_match() -> dict:
    return {
        "found": False,
        "price": None,
        "page": None,
        "match_score": 0.0,
        "description_matched": None,
    }


def _price_of(item: dict):
    price = item.get("unit_cost_pdf")
    if price is None:
        price = item.get("unit_cost")
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        return None
    return float(price)


def match_template_item(template: dict, items: list) -> dict:
    """Busca el mejor item del PDF para una plantilla.

    ``found`` es True si existe al menos un candidato con alguna palabra en
    comun. ``match_score`` indica si ese candidato es confiable; un falso
    positivo queda visible con score bajo en lugar de desaparecer.
    """
    hint = template.get("search_hint") or template.get("description") or ""
    best_item = None
    best_score = 0.0

    for item in items or []:
        description = item.get("description") or ""
        score = score_match(hint, description)
        if score > best_score:
            best_item = item
            best_score = score

    if best_item is None:
        return _sin_match()

    return {
        "found": True,
        "price": _price_of(best_item),
        "page": best_item.get("page"),
        "match_score": best_score,
        "description_matched": best_item.get("description"),
    }


def check_section_coverage(section_id: str, items: list) -> list:
    """Cobertura de todos los items plantilla de una seccion, en su orden."""
    if section_id not in TEMPLATES:
        raise ValueError(f"Seccion sin plantilla: {section_id}")

    return [
        match_template_item(template, items)
        for template in TEMPLATES[section_id]
    ]
