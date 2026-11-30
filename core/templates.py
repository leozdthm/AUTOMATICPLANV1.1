"""
core/templates.py
Plantillas base de items por seccion.
Cada seccion tiene sus items tipicos precargados con is_template=True.
Estos items se buscan automaticamente en el PDF cargado usando search_hint.
"""

TEMPLATES = {
    "bb_clearing": [
        {"description": "LIMPIEZA MANUAL DE TERRENO PARA REPLANTEO", "search_hint": "limpieza manual terreno replanteo", "unit": "m2", "quantity": 0.0},
        {"description": "LIMPIEZA Y DESARRAIGUE",                     "search_hint": "limpieza desarraigue",              "unit": "m2", "quantity": 0.0},
        {"description": "EXCAVACIÓN COMÚN CON RETROEXCAVADORA",       "search_hint": "excavacion comun retroexcavadora",  "unit": "m3", "quantity": 0.0},
        {"description": "RELLENO COMPACTADO CON MATERIAL SELECTO",    "search_hint": "relleno compactado material selecto","unit": "m3", "quantity": 0.0},
    ],
    "bb_sitework": [
        {"description": "REPLANTEO Y DEMARCACIÓN",                    "search_hint": "replanteo demarcacion",             "unit": "m",  "quantity": 0.0},
        {"description": "EXCAVACIÓN MANUAL",                          "search_hint": "excavacion manual",                 "unit": "m3", "quantity": 0.0},
        {"description": "RELLENO COMPACTADO CON MATERIAL SELECTO",    "search_hint": "relleno compactado material selecto","unit": "m3", "quantity": 0.0},
        {"description": "SUBBASE GRANULAR",                           "search_hint": "subbase granular",                  "unit": "m3", "quantity": 0.0},
        {"description": "CONCRETO DE 3000 psi (HECHO EN SITIO)",             "search_hint": "concreto 3000 psi sitio",          "unit": "m3", "quantity": 0.0},
    ],
    "bb_vertical": [
        {"description": "CONCRETO DE 3000 psi (HECHO EN SITIO)",             "search_hint": "concreto 3000 psi sitio",          "unit": "m3", "quantity": 0.0},
        {"description": "ACERO DE REFUERZO",                         "search_hint": "acero refuerzo",                    "unit": "kg", "quantity": 0.0},
        {"description": "FORMALETA DE PLYWOOD REGULAR",              "search_hint": "formaleta plywood regular",         "unit": "m2", "quantity": 0.0},
        {"description": "MURO DE BLOQUES DE CEMENTO DE 6\"",         "search_hint": "muro bloques cemento 6",            "unit": "m2", "quantity": 0.0},
        {"description": "REPELLO DE PAREDES INTERIORES Y EXTERIORES","search_hint": "repello paredes interiores exteriores","unit": "m2", "quantity": 0.0},
    ],
    "bb_design": [
        {"description": "DISEÑO ARQUITECTÓNICO",                     "search_hint": "diseno arquitectonico",             "unit": "Glb", "quantity": 1.0},
        {"description": "DISEÑO ESTRUCTURAL",                        "search_hint": "diseno estructural",                "unit": "Glb", "quantity": 1.0},
    ],
    "bo1_interiors": [
        {"description": "PINTURA LÁTEX INTERIOR",                    "search_hint": "pintura latex interior",            "unit": "m2", "quantity": 0.0},
        {"description": "PISO DE CERÁMICA",                          "search_hint": "piso ceramica",                     "unit": "m2", "quantity": 0.0},
        {"description": "CIELO RASO DE TABLA YESO",                  "search_hint": "cielo raso tabla yeso",             "unit": "m2", "quantity": 0.0},
    ],
}


def get_template(section_id: str) -> list:
    return TEMPLATES.get(section_id, [])


def get_all_section_ids() -> list:
    return list(TEMPLATES.keys())
