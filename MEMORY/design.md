# Diseño técnico

> Arquitectura y contratos entre módulos. Se actualiza cuando cambia la estructura técnica, no en cada bug.
> Última revisión: **2026-12-01**

## 1. Principio general

La app es un monolito de escritorio con separación por capas **de facto**:

```text
main.py                       arranque + gate de auth
ui/                           presentación (CustomTkinter)
core/                         dominio + infraestructura (PDF, Excel, estado, auth)
data/                         plantillas y catálogos (fuente de verdad)
tools/                        scripts auxiliares
build/, AutomaticPlant/build/ artefactos Nuitka (no editar)
MEMORY/                       contexto, diseño, progreso, decisiones
```

No hay inyección de dependencias ni interfaces formales. Los módulos se importan directo y comparten rutas relativas. La dirección objetivo es introducir **servicios de aplicación** que envuelvan el dominio sin reescribir la UI de golpe.

## 2. Capas y responsabilidades

| Capa | Módulos | Debe | No debe |
|---|---|---|---|
| Presentación | `ui/` | Mostrar, capturar entrada, orquestar llamadas a `core/`. | Calcular fórmulas de negocio nuevas, leer Excel/PDF directamente. |
| Dominio | `core/calc_engine.py`, `core/calculator.py` (adaptador), `core/pdf_coverage.py`, `core/templates.py`, `core/project_state.py` | Reglas de negocio, modelo de proyecto/sección/ítem, totales, cobertura de plantillas contra el PDF. | Depender de widgets o de rutas de UI. |
| Infraestructura | `core/pdf_engine.py`, `core/cost_library.py`, `core/excel_exporter.py`, `core/excel_template_manager.py`, `core/auth_service.py` | Leer/escribir PDF, XLSX, Supabase, archivos. | Decidir reglas de negocio. |
| Composición | `main.py`, `ui/main_window.py` | Construir objetos y conectar flujos. | Contener lógica de formato o cálculo. |

## 3. Modelo de secciones: fijas vs. variables

Regla de negocio (requisito del cliente):

- **Fijas, siempre presentes en toda licitación:** `Clearing & Grubbing` (`1.0`, id `bb_clearing`) y `Site Work` (`2.0`, id `bb_sitework`).
- **Variables:** cualquier otra sección (`Vertical Construction`, `Design After Award`, `Interiors Package`, APUS, Base de Datos, DBA, Personal, Equipos, etc.) se elige por proyecto.

Estado actual del código (actualizado 2026-12-01):

- `core/project_state.py` define `FIXED_SECTIONS`, `FIXED_SECTION_IDS` y `FIXED_SECTION_LABELS`.
- `DEFAULT_SECTIONS` contiene **solo** las 2 fijas. Una sesión vacía arranca únicamente con ellas.
- `reset_sections(selected_labels, bid_names)` recrea el proyecto con las 2 fijas (siempre en `Base Bid`) más las variables elegidas, sin duplicados y repartiendo las variables round-robin entre los BID Options.
- `ensure_fixed_sections()` migra proyectos legados que no tenían las fijas al cargar `.apjson`.
- `remove_section()` devuelve `False` y no elimina si la sección tiene `locked=True`.
- El diálogo “Nuevo Proyecto” muestra las fijas preseleccionadas, deshabilitadas y rotuladas “(fija)”; `_confirm` las incluye siempre.
- `load_templates_from_pdf()` carga plantillas solo en `FIXED_SECTION_IDS`.

Contrato:

1. Las 2 fijas se crean siempre, con `locked=True`, sin pasar por el checkbox de selección.
2. El resto de secciones se agrega solo si el usuario las marca.
3. `ProjectState` no precarga secciones variables al crear un proyecto nuevo.
4. El sidebar y `ProjectState.sections` reflejan la misma lista después de crear/abrir un proyecto.

## 4. Contrato del ítem

Todo ítem es un `dict` con un mínimo común y campos por esquema. El exportador y la tabla de sección leen el mismo diccionario, pero **no comparten una función única de totales** (deuda).

Campos base:

```python
{
  "item_id", "description", "unit", "quantity",
  "unit_cost_pdf", "unit_cost", "source_pdf_page",
  "calculated_totals", "is_template",
  "apus_key", "apus_activity"
}
```

Reglas:

- `item_id` debe ser único dentro de la sección y estable durante la vida del ítem. Se genera comprobando los IDs existentes y `ensure_unique_item_ids()` repara proyectos legados con duplicados al cargar o abrir la sección.
- `quantity` y `unit_cost` son la fuente del costo directo para los esquemas genéricos.
- Los esquemas especiales (Personal, Equipos, Transporte, Maquinaria, Material Obra Civil, DBA, Administración) tienen campos y subtotales propios. Deben converger a una función de totales por tipo.

## 5. Contrato de cálculo

`core/calc_engine.py` es la fuente única de cálculo. `core/calculator.py` es un
adaptador delgado que conserva la API histórica para la UI y el exportador.

```text
c_directo = unit_cost * quantity
aiu_val   = ROUNDUP(c_directo * aiu_pct, 0)
fin_base  = c_directo * fin_pct
fin_cost  = fin_base * loan_rate * loan_months
subtotal  = c_directo + aiu_val + fin_cost
final     = final_override si existe, si no subtotal / trm
```

Para una sección, el total neto (`O4`) es la suma de `final` de sus ítems. Para
el precio real (`K`) se suman los indirectos prorrateados con
`allocate_overheads()`.

Reglas:

- Los parámetros viven en `ProjectState` y se editan en `ParamsDialog`.
- `aiu_pct` sale de `project.aiu_pct`; `trm` es 1.0 en esta fase.
- Ninguna hoja exportada debe recalcular con constantes propias; debe recibir los parámetros del proyecto o los totales ya calculados.
- `final_override` permite replicar precios manuales del libro y la edición del usuario.
- La regla de redondeo quedó resuelta: AIU usa `ROUNDUP` a entero, como el libro del cliente (ver `decisions.md`, 2026-11-30).

## 6. Contrato de exportación

`core/excel_exporter.py`:

1. Crea siempre 3 hojas canónicas: `Bidding SCH Client`, `Bidding SCH Real`, `Breakdown`.
2. Agrega una hoja por cada sección objetivo.
3. Elige el builder por el **label** de la sección (frágil, deuda #9).
4. `core/excel_template_manager.py` copia hojas de plantillas externas conservando estilos, merges, anchos y altos.

Reglas:

- `data/` es la única fuente de plantillas.
- Si falta una plantilla requerida, el error debe ser visible y accionable, no silencioso.
- La exportación debe ser determinista y verificable con golden files.

## 7. Contrato de persistencia

- Proyecto: `.apjson` con `ProjectState.to_dict()` / `load()`.
- Último proyecto: `data/last_project.json` (solo precarga del diálogo).
- Caché de PDF: `*_cache.json` junto al PDF, con `version` del parser y lista `items`.
- Catálogos: `data/APUSPLANT.xlsx`, `data/BDPLANT.xlsx`.

Reglas:

- El caché del PDF se invalida si cambia `PARSE_VERSION` o si el PDF es más nuevo que el caché. Los cachés viejos con formato de lista se descartan.
- Mantener compatibilidad con el esquema existente o agregar migración versionada.
- No guardar tokens ni credenciales en `.apjson` ni en `last_project.json`.
- Validar rutas antes de escribir; no salir de `data/` ni del destino elegido por el usuario.

## 8. Contrato de cobertura PDF

`core/pdf_coverage.py` cruza los ítems plantilla de una sección (`core/templates.py`) con la lista de ítems ya extraídos por `PDFEngine`.

```python
check_section_coverage(section_id, items) -> [
    {
        "found": bool,
        "price": float | None,
        "page": int | None,
        "match_score": float,          # 0..1
        "description_matched": str | None,
    },
    ...
]
```

Reglas:

- Función pura: no lee archivos, no toca UI y no escribe caché. El llamador pasa `pdf_engine.items`.
- `found=True` significa que existe al menos un candidato con solapamiento de palabras; **no** significa que sea confiable.
- `match_score < MATCH_SCORE_THRESHOLD (0.75)` marca un falso positivo probable para revisión manual. Nunca se descarta silenciosamente.
- `score_match` combina cobertura de palabras, similitud de secuencia y bonus de frase; ignora tildes, mayúsculas y stopwords.
- Si `section_id` no tiene plantilla, lanza `ValueError`.
- No reutiliza `search_best`: su filtro “todas las palabras” ocultaría los falsos positivos parciales (ver `decisions.md`, 2026-12-01).

## 9. Contrato de autenticación

`core/auth_service.py`:

1. Carga `.env` (fallback `.env.example`).
2. Hace password grant contra Supabase con la `anon key`.
3. Consulta `memberships` del usuario.
4. Verifica `status=active` y `expires_at`.

Deuda de diseño: la decisión de acceso ocurre en el cliente. El contrato objetivo es que el servidor (RLS, función o entitlement firmado) sea la autoridad, y que el cliente solo refleje el resultado.

## 10. Errores y logging

- Hoy hay `except Exception: pass` en puntos críticos de exportación y UI.
- Contrato objetivo: un único módulo de logging, errores esperados mostrados al usuario, errores inesperados registrados con contexto (módulo, operación, archivo, sección).
- Nunca registrar tokens, contraseñas ni datos personales.

## 11. Rendimiento

- La carga de PDF usa hilo; la exportación es síncrona.
- `copy_sheet_from_template` recarga el workbook por hoja.
- Objetivo: exportación en hilo con progreso, caché de plantillas, invalidación de caché por `mtime`/hash y métricas por etapa.

## 12. Evolución recomendada

Sin reescritura total, en este orden:

1. Extraer un `services/` o `application/` con casos de uso: crear proyecto, agregar ítem, calcular, exportar, autenticar.
2. Introducir dataclasses para `Project`, `Section`, `Item` manteniendo serialización compatible.
3. Centralizar configuración (contrato, orden, rutas, versión, parámetros por defecto).
4. Reemplazar el ruteo por label por un `template_key` explícito en cada sección.
5. Unificar totales por tipo de sección en una sola función de dominio. **Parcial 2026-11-30:** los esquemas genéricos ya usan `calc_engine`; faltan Personal, Equipos, Transporte, Maquinaria y Material Obra Civil.
6. Agregar logging y tests antes de tocar la exportación.
