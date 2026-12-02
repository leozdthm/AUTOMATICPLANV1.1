# AGENTS.md — AutomaticPlant

> Fuente de verdad operativa para cualquier agente que trabaje en este repositorio.
> Última revisión: **2026-12-01**
> Antes de tocar código, lee también `MEMORY/context.md`, `MEMORY/design.md`, `MEMORY/progress.md` y `MEMORY/decisions.md`.

---

## 1. Qué es este repositorio

**AutomaticPlant** es una aplicación de escritorio Windows para **presupuestar obras de construcción** con formato de licitación tipo *Bidding Schedule / Price Breakdown* (Panamá, contratos USACE, CLIN, AIU, BID Options, APUS, DBA, etc.).

Stack actual:

- Python **3.14** (`.venv`)
- **CustomTkinter** para la UI
- **pdfplumber** para extraer la base de costos desde PDF
- **openpyxl** para catálogos y exportación Excel
- **Supabase Auth + tabla `memberships`** para el acceso
- **Nuitka** para generar `main.exe` (artefactos en `build/` y `AutomaticPlant/build/`)

El objetivo inmediato no es reescribir la app, sino **endurecerla y profesionalizarla** en tres pilares:

1. **Seguridad**
2. **Automatización**
3. **Optimización**

Toda decisión nueva debe registrar su impacto en esos tres pilares.

---

## 2. Reglas no negociables

1. **La app debe seguir arrancando y exportando.** No se acepta un cambio que rompa `python main.py` o `export_to_excel`.
2. **No editar `build/` ni `AutomaticPlant/build/`.** Son artefactos generados por Nuitka. El código fuente vive en `main.py`, `core/`, `ui/` y `tools/`.
3. **No commitear secretos.** La `anon key` de Supabase es pública por diseño; la `service_role`, el JWT secret, contraseñas y tokens **nunca** van al repo, al build ni a logs.
4. **No borrar ni renombrar los Excel de `data/` sin autorización.** Son plantillas contractuales y fuente de costos. Muchos `*_check.xlsx` son salidas de prueba y se pueden regenerar; los archivos base **no**.
5. **No cambiar fórmulas de negocio sin decisión escrita.** AIU, financiación, redondeos y totales tienen impacto contractual.
6. **No afirmar que algo funciona sin ejecutarlo.** Si no se probó, se dice “no verificado”.
7. **Toda modificación relevante actualiza `MEMORY/progress.md`.** Si cambia una regla o arquitectura, también `MEMORY/decisions.md`.
8. **Cambios pequeños y verificables.** Un cambio = un objetivo = una verificación.
9. **La UI habla español.** Los identificadores de código pueden estar en inglés.
10. **Si un cambio toca seguridad, se documenta explícitamente** el riesgo, el control aplicado y lo que queda pendiente.
11. **Las secciones fijas son intocables:** toda licitación parte de **Clearing & Grubbing (1.0)** y **Site Work (2.0)**. Es requisito del cliente. Las demás secciones son variables por proyecto.

---

## 3. Puesta en marcha

Ejecutar siempre desde la raíz del proyecto (`...\AUTOMATICPLANV1.1\AUTOMATICPLANT`), porque `ProjectState` y el exportador usan rutas relativas `data/...`.

```powershell
cd C:\WorkSaaS\AUTOMATICPLANV1.1\AUTOMATICPLANT

# Dependencias
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Ejecutar con login Supabase (comportamiento por defecto)
.\.venv\Scripts\python.exe main.py

# Ejecutar sin login para desarrollo local
$env:AUTOMATICPLANT_AUTH="0"; .\.venv\Scripts\python.exe main.py

# Verificación de sintaxis
.\.venv\Scripts\python.exe -m compileall -q core ui main.py tools

# Golden de cálculo contra el libro del cliente (debe imprimir PASS)
.\.venv\Scripts\python.exe tools\test_calc_golden.py

# Cobertura PDF por ítem con fixture sintético (7 tests)
.\.venv\Scripts\python.exe tools\test_pdf_coverage.py

# Secciones fijas: creación, migración, bloqueo y plantillas (9 tests)
.\.venv\Scripts\python.exe tools\test_fixed_sections.py

# Contrato/orden configurables del resumen oficial (4 tests)
.\.venv\Scripts\python.exe tools\test_export_header.py

# Regenerar el golden desde el libro (solo si cambia el libro fuente)
.\.venv\Scripts\python.exe tools\golden_extract.py

# Smoke test de exportación (genera data/out_test_sections.xlsx)
.\.venv\Scripts\python.exe tools\test_export_sections.py
```

Notas:

- `data/` **no se versiona** desde 2026-12-02. Un clon nuevo debe recibir las plantillas/catálogos por instalador o copia controlada; sin ellas la app no exporta igual.
- `AUTOMATICPLANT_AUTH` acepta `1/true/yes/on` para activar login. Cualquier otro valor lo desactiva.
- `core/auth_service.py` carga `.env` y, si no existe, usa `.env.example` como fallback.
- No hay framework de tests ni CI configurados todavía. `tools/test_export_sections.py` es un smoke test manual.
- No hay script de build versionado. Las carpetas `build/` y `AutomaticPlant/build/` son salidas Nuitka; no reconstruir sin confirmar el comando y el entorno.

---

## 4. Arquitectura actual

```text
main.py
  └── ui/login_window.py          (si AUTOMATICPLANT_AUTH está activo)
        └── ui/main_window.py
              ├── core/pdf_engine.py
              ├── core/project_state.py ── core/templates.py
              │                          └── core/cost_library.py
              ├── core/calculator.py
              ├── ui/views/dashboard_view.py
              ├── ui/views/section_view.py
              ├── ui/widgets/sidebar.py
              └── core/excel_exporter.py ── core/excel_template_manager.py
```

| Ruta | Responsabilidad |
|---|---|
| `main.py` | Punto de entrada y gate de autenticación. |
| `core/auth_service.py` | Login Supabase, validación de membresía activa y vigente. |
| `core/project_state.py` | Estado central, secciones, ítems, persistencia `.apjson`, sync a APUS/DBA. |
| `core/pdf_engine.py` | Extracción y búsqueda de ítems del PDF de costos. |
| `core/pdf_coverage.py` | Cobertura/precio por ítem plantilla contra los ítems del PDF; score de confianza y falsos positivos visibles. |
| `core/cost_library.py` | Carga y búsqueda en catálogos Excel (APUS y Base de Datos). |
| `core/calc_engine.py` | Motor puro de cálculo: ítem, sección, indirectos y bid schedule. **Fuente única de fórmulas.** |
| `core/calculator.py` | Adaptador delgado que conserva la API histórica y delega en `calc_engine`. |
| `core/templates.py` | Ítems plantilla por sección estándar. |
| `core/excel_exporter.py` | Generación del Excel final y enrutamiento por tipo de sección. |
| `core/excel_template_manager.py` | Copia de hojas de plantilla conservando estilos, merges y dimensiones. |
| `ui/main_window.py` | Ventana principal, topbar, proyecto, PDF, export, diálogo Nuevo Proyecto. |
| `ui/views/section_view.py` | Tabla y edición de ítems según el esquema de la sección. |
| `ui/views/dashboard_view.py` | Resumen financiero y listado de secciones. |
| `ui/widgets/sidebar.py` | Navegación, agrupación por BID y eliminación de secciones. |
| `ui/widgets/params_dialog.py` | Edición de AIU, financiación, tasa y meses. |
| `ui/widgets/add_section_dialog.py` | Alta de sección y Bid Group. |
| `ui/theme.py` | Tokens de color y fuentes. |
| `tools/` | Scripts auxiliares de inspección, generación y smoke test. |
| `data/` | Plantillas Excel, catálogos, PDFs de ejemplo y salidas de prueba. **No se versiona desde 2026-12-02**: se mantiene local y se entrega por instalador/copia controlada. |
| `MEMORY/` | Contexto, diseño, progreso y decisiones del proyecto. |

### Secciones fijas vs. variables (requisito del cliente)

Toda licitación usa **siempre** estas dos secciones base:

| # | id | Label | Comportamiento |
|---|---|---|---|
| 1.0 | `bb_clearing` | Clearing & Grubbing | **Fija**: siempre presente, no se elimina. |
| 2.0 | `bb_sitework` | Site Work | **Fija**: siempre presente, no se elimina. |

Las demás secciones son **variables por proyecto** y se agregan/eligen según la licitación. `ProjectState.DEFAULT_SECTIONS` contiene **solo** las 2 fijas; las variables se crean al confirmar “Nuevo Proyecto”.

Consecuencia de diseño:

- El **sidebar** inicia con las 2 fijas (intencional, no es un bug).
- `ProjectState` precarga 5 por defecto; al crear un proyecto nuevo, el diálogo reemplaza la lista por lo que el usuario seleccione.
- **Implementado 2026-12-01:** el diálogo “Nuevo Proyecto” muestra las 2 fijas preseleccionadas y deshabilitadas, y `_confirm` las incluye siempre. `ProjectState.reset_sections()` recrea la lista con las fijas + variables elegidas; `ensure_fixed_sections()` migra `.apjson` legados. Cubierto por `tools/test_fixed_sections.py`.

### Módulos duplicados / no usados

Existen versiones antiguas que **no** importa `main_window.py`:

- `ui/views/sidebar.py`
- `ui/widgets/dashboard_view.py`
- `ui/widgets/project_state.py`

No usarlas como referencia. La versión activa es la indicada en la tabla.

### Carpetas basura

`{core,ui` y `{core,ui,assets,data,output}` son restos de una expansión de llaves mal ejecutada. No contienen código activo. Se pueden eliminar cuando se haga limpieza, nunca sin verificar antes.

---

## 5. Flujo de datos

1. `main.py` autentica contra Supabase (opcional por env).
2. `MainWindow` crea `PDFEngine`, `ProjectState` y `Calculator`.
3. `ProjectState.__init__` carga `data/APUSPLANT.xlsx` y `data/BDPLANT.xlsx` en `CostLibrary`.
4. “Nuevo proyecto” reemplaza secciones e ítems y guarda `data/last_project.json`.
   - La selección parte de las **2 secciones fijas** (Clearing & Grubbing y Site Work) más las variables que el usuario marque.
5. “Cargar PDF” ejecuta `PDFEngine.load_pdf` en un hilo; usa caché `*_cache.json` si existe.
6. En una sección, la búsqueda combina:
   - ítems del PDF,
   - catálogo `Base de Datos`,
   - ítems `APUS`.
7. Al agregar un ítem se puede replicar en las secciones APUS/DBA mediante `sync_catalog`.
8. `Calculator` calcula los totales mostrados en UI.
9. “Exportar Excel” genera:
   - `Bidding SCH Client`
   - `Bidding SCH Real`
   - `Breakdown`
   - una hoja por cada sección del proyecto.

---

## 6. Modelo de datos

`ProjectState` mantiene:

- Datos del proyecto: `project_name`, `project_number`, `location`, `client`, `date`.
- Parámetros: `aiu_pct`, `fin_pct`, `loan_rate`, `loan_months`.
- `sections`: lista de `{id, bid, label, num, locked}`.
- `items`: diccionario `{section_id: [item, ...]}`.
- `pdf_path`, `templates_loaded`, `_section_counter`.
- `cost_library`.

Campos base de un ítem:

```python
{
  "item_id", "description", "unit", "quantity",
  "unit_cost_pdf", "unit_cost", "source_pdf_page",
  "calculated_totals", "is_template",
  "apus_key", "apus_activity"
}
```

Campos adicionales según el tipo de sección:

- **MAT CAMPAMENT:** `clin`, `peso`, `factor`.
- **PERSONAL:** `cargo`, `salario_base`, `horas_extra`, `viaticos`, `prestaciones`, `prima_localizacion`, `subtotal`, `meses_obra`, `valor_parcial`, `factor_obra`, `dias_hombre`.
- **EQUIPOS:** `cantidad`, `peso`, `combustible`, `costo_combustible`, `factor`, `subtotal`.
- **TRANSPORTE:** `peso_total`, `porcentaje`, `peso_real`, `costo_terrestre`.
- **GASTOS DISEÑO:** `costdis`, `costppto`.
- **ADMINISTRACIÓN:** `cantidades`, `valores`, `total`, `factor`, `vr_a_cargar`.
- **DBA:** `category`, `qty`, `month_salary`, `months_duration`, `total_payroll`.
- **MATERIAL OBRA CIVIL:** `fase1`, `fase2`, `fase3`, `observaciones`, `total`, `precio_unit`, `costo_mat`, `costo_transp`, `costo_total`, `subtotal`, `material_block`.
- **MAQUINARIA:** `equipo`, `cant`, `horas`, `costo_horas`, `transporte`, `total`, `subtotal`.

### Fórmula financiera vigente

La fuente única es `core/calc_engine.py`. `core/calculator.py` solo adapta la API.

```text
c_directo = unit_cost * quantity
aiu_val   = ROUNDUP(c_directo * aiu_pct, 0)
fin_base  = c_directo * fin_pct
fin_cost  = fin_base * loan_rate * loan_months
subtotal  = c_directo + aiu_val + fin_cost
final     = final_override si existe, si no subtotal / trm
```

Valores por defecto: `aiu_pct=0.15`, `fin_pct=0.50`, `loan_rate=0.015`, `loan_months=4`, `trm=1.0`.

El total neto de una sección (`O4`) es la suma de `final` de sus ítems. El precio real (`K`) suma los indirectos prorrateados por `allocate_overheads()`.

---

## 7. Enrutamiento de secciones a Excel

`core/excel_exporter.py` decide la hoja por el **label** de la sección:

| Label / condición | Destino |
|---|---|
| `DBA` / `BDA` | Plantilla `Summit_W9127826SA005_AH_15.08.26.xlsx`, hoja `12. DBA `. |
| `APUS` o contiene `APUS` | `data/APUSPLANT.xlsx`, hoja `4. APUS`. |
| `Base de Datos` o `BDA` | `data/BDPLANT.xlsx`, hoja `5. Base de Datos.`. |
| `Design After Award` / `Interior Package` | Plantilla `0-Hato Rincon HAP 83012(CL-3-6-26).xlsx`. |
| Secciones con `num` en `1.0`–`5.0` | Plantilla Hato Rincón (con fallback). |
| `MAT` + `CAMP` | Layout propio `_build_mat_campament_image_sheet`. |
| `PERSONAL` / `COSTOS PERSONAL` | `_build_personal_sheet`. |
| `EQUIPOS` | `_build_equipment_sheet`. |
| `TRANSPORTE` | `_build_transport_sheet`. |
| `ADMINISTRACION` / `ADMIN` | `_build_administracion_sheet`. |
| `GASTOS DISEÑO` / `GASTOS DISENO` | `_build_design_sheet`. |
| `MATERIAL OBRA CIVIL` | `_build_material_obra_civil_sheet`. |
| `MAQUINARIA` | `_build_maquinaria_sheet`. |
| Cualquier otra | Hoja genérica `_build_section_sheet`. |

**Regla de mantenimiento:** el ruteo por label es frágil. Si se agrega una sección nueva, actualizar también:
1. `ui/views/section_view.py` (`_get_section_schema` y columnas).
2. `core/project_state.py` (`add_item` y campos por tipo).
3. `core/excel_exporter.py` (builder y ruteo).
4. `MEMORY/context.md` (si cambia el alcance).

---

## 8. Convenciones de código

- Imports absolutos desde la raíz: `from core...`, `from ui...`.
- Mantener la separación actual: **UI no debe contener fórmulas de negocio nuevas**; si se agrega cálculo, va en `core/`.
- No introducir dependencias nuevas sin justificar impacto en build, seguridad y tamaño del ejecutable.
- Preferir funciones pequeñas y nombres explícitos.
- Los errores esperados se muestran al usuario; los inesperados se registran y no se silencian con `except Exception: pass`.
- No usar `eval`, `exec`, macros ni fórmulas construidas con datos no confiables.
- No hardcodear rutas absolutas de la máquina del desarrollador.
- Los textos visibles al usuario van en español; los nombres técnicos en inglés.
- Mantener compatibilidad con el esquema de `.apjson` existente o agregar migración.

---

## 9. Invariantes de Seguridad

### Estado actual

- La app usa **Supabase Auth** con `anon key`.
- La validación de membresía se hace **en el cliente** (`core/auth_service.py`): login, consulta `memberships`, verifica `status=active` y `expires_at`.
- El token de sesión vive solo en memoria; no se persiste.
- `.env.example` contiene URL y anon key de un proyecto Supabase.
- El build contiene un `.env` dentro de `main.dist`.

### Reglas

1. **Nunca** incluir `service_role`, JWT secret ni contraseñas en el cliente, el repo o el build.
2. La `anon key` es un identificador público, pero su uso debe estar protegido por **RLS**. No asumir que la seguridad del cliente es suficiente.
3. Toda operación sensible futura debe validarse en servidor o mediante un entitlement firmado; el cliente no es una frontera de seguridad.
4. No persistir tokens en texto plano. Si se implementa “recordar sesión”, usar el almacén seguro del sistema operativo.
5. Forzar HTTPS en la URL de Supabase. Rechazar `http://` salvo entorno local explícito.
6. No registrar tokens, contraseñas, correos completos ni datos personales en logs.
7. Tratar PDFs y XLSX como **entrada no confiable**: validar existencia, extensión, tamaño y rutas; no ejecutar macros; no confiar en fórmulas.
8. Validar rutas de archivos para evitar escrituras fuera de `data/` o del destino elegido por el usuario.
9. Los artefactos de release deben ser reproducibles y, cuando exista auto-update, **firmados y verificados**.
10. Antes de distribuir un build, revisar que no incluya secretos ni `.env` con datos reales.

### Deuda de seguridad prioritaria

- Sacar `.env` del build o reemplazarlo por configuración inyectada en tiempo de ejecución.
- Implementar refresh de token y logout real.
- Mover la validación de membresía a un punto no evitable por el cliente.
- Agregar auditoría de accesos y cambios.
- Revisar RLS de `memberships` y futuras tablas.

---

## 10. Invariantes de Automatización

Objetivo: que las tareas repetibles se ejecuten con un comando y fallen de forma visible.

1. **Una sola fuente de verdad para plantillas:** `data/`. No crear copias nuevas sin registrar la decisión.
2. **Export determinista:** mismo proyecto + mismas plantillas = mismo contenido. Evitar fechas/valores aleatorios no controlados.
3. **Tests obligatorios para cambios de exportación:** al menos un smoke test que genere el workbook y valide nombres de hojas, filas clave y totales.
4. **Validación de plantillas:** antes de exportar, verificar que existan las hojas requeridas y avisar si falta una.
5. **CI futura:** compilación, tests, export golden-file y verificación de secretos.
6. **Build reproducible:** script versionado, versión de Python fijada, dependencias fijadas y hash del artefacto.
7. **Auto-update futuro:** canal, firma, rollback y verificación de integridad.
8. **Automatizar la carga de catálogos** cuando cambien los Excel, con invalidación de caché.
9. **Nada de pasos manuales silenciosos:** si un proceso requiere intervención, debe quedar documentado y avisado.
10. **Registrar cada automatización en `MEMORY/progress.md`.**

### Automatizaciones recomendadas (orden)

1. Smoke test de exportación por cada tipo de sección.
2. Golden files para las 3 hojas canónicas.
3. Validación de plantillas y catálogos al iniciar.
4. Script de build Nuitka versionado.
5. Chequeo de secretos en pre-commit/CI.
6. Test de login con Supabase mockeado.
7. Auto-update firmado.

---

## 11. Invariantes de Optimización

1. **No bloquear la UI.** Carga de PDF y búsqueda ya usan hilos; la exportación actual es síncrona y puede congelar la ventana. Moverla a un hilo con progreso.
2. **No recargar Excel innecesariamente.** `copy_sheet_from_template` hace `load_workbook` por cada hoja; cachear plantillas o cargar una vez por exportación.
3. **Cachear con invalidación.** El caché del PDF debe invalidarse por `mtime` o hash, no solo por existir.
4. **Medir antes de optimizar.** Usar `cProfile`, tiempos de exportación y tamaño de memoria; no optimizar por intuición.
5. **Evitar trabajo O(n²)** en búsquedas y normalizaciones repetidas.
6. **Mantener el arranque rápido.** No cargar catálogos gigantes si el usuario aún no va a presupuestar; evaluar carga diferida.
7. **Presupuesto de rendimiento:** definir y documentar tiempos objetivo para arranque, búsqueda y exportación.
8. **Observabilidad mínima:** logs estructurados, tiempos por etapa y errores con contexto.
9. **No sacrificar claridad por microoptimizaciones** sin medición.

---

## 12. Deuda técnica conocida

| # | Problema | Archivo | Impacto | Estado |
|---|---|---|---|---|
| 1 | `item_id` se generaba con `len(items)` y colisionaba al borrar un ítem intermedio, dejando la sección en blanco (`TclError` en el `Treeview`). | `core/project_state.py`, `ui/views/section_view.py` | Alto: rompía la vista de la sección. | **Resuelto 2026-11-30**: ID seguro, `ensure_unique_item_ids()` al cargar/abrir y guard de error en UI. |
| 2 | “Nuevo Proyecto” no fuerza las 2 secciones fijas y `ProjectState` precargaba 5 por defecto. | `ui/main_window.py`, `core/project_state.py` | Medio: puede omitirse una sección obligatoria. | **Resuelto 2026-12-01**: fijas bloqueadas, `reset_sections()`, migración y 9 tests. |
| 3 | Los botones “Bidding Schedule” y “Breakdown” no tienen acción. | `ui/widgets/sidebar.py`, `ui/main_window.py` | Bajo/medio: funcionalidad muerta. | Pendiente |
| 4 | No se puede abrir una sección sin PDF, aunque existan catálogos Excel. | `ui/main_window.py`, `ui/views/section_view.py` | Medio: bloquea flujo alternativo. | **Resuelto 2026-12-01**: la sección abre sin PDF; se avisa en el panel y la búsqueda sigue funcionando contra catálogos APUS/Base de Datos. |
| 5 | Contrato `W9127826SA002` y orden `SBA27001` hardcodeados. | `core/excel_exporter.py`, `core/project_state.py`, `ui/widgets/params_dialog.py` | Alto: datos contractuales incorrectos. | **Parcial 2026-12-01**: ahora son `project.contract_number` y `project.order_ref`, editables en Parámetros; los defaults históricos se conservan. Falta confirmar el valor correcto por proyecto. |
| 6 | `.env` incluido en el build. | `build/main.dist/.env`, `AutomaticPlant/build/main.dist/.env` | Alto: riesgo de distribución de configuración. | Pendiente |
| 7 | `except Exception: pass` oculta fallos de exportación/estilos. | Varios | Medio: errores silenciosos. | **Parcial 2026-12-01**: `excel_template_manager` y los 3 fallbacks de `excel_exporter` ahora registran el error con `logging.warning(..., exc_info=True)`; quedan los `except` de UI. |
| 8 | DBA depende de un archivo específico de Summit. | `core/excel_exporter.py` | Alto si falta la plantilla. | Documentado |
| 9 | Ruteo de secciones por label, no por clave explícita. | `core/excel_exporter.py` | Medio: frágil ante renombres. | Pendiente |
| 10 | Totales de Personal/Equipos/Maquinaria no siempre coinciden con `Calculator`. | `ui/views/section_view.py`, `core/excel_exporter.py` | Alto: posible descuadre. | **Parcial 2026-11-30**: esquemas genéricos ya usan `calc_engine`; faltan los especiales. |
| 11 | Módulos duplicados y carpetas basura. | `ui/views/sidebar.py`, `ui/widgets/dashboard_view.py`, `ui/widgets/project_state.py`, `{core,ui...}` | Bajo: confusión. | Pendiente |
| 12 | Exportación síncrona en el hilo de UI. | `ui/main_window.py` | Medio: congelamiento. | **Resuelto 2026-12-01**: exportación en hilo con estado “Exportando…” y guard para evitar doble clic; el resultado vuelve con `after`. Interacción manual **no verificada**. |
| 13 | Sin tests ni CI. | Repo | Alto: regresiones. | **Parcial 2026-11-30**: golden de cálculo + smoke de exportación; falta CI. |
| 14 | Sin refresh/logout/expiración proactiva de sesión. | `core/auth_service.py` | Medio: UX y seguridad. | Pendiente |
| 15 | `CostLibrary` y plantillas Excel se cargan desde rutas relativas. | `core/project_state.py`, `core/excel_exporter.py` | Medio: falla si cambia el cwd. | Documentado |

No arreglar toda la tabla de golpe. Elegir un ítem, registrar el plan en `MEMORY/progress.md`, implementar y verificar.

---

## 13. Protocolo de memoria

### Antes de empezar

1. Leer `MEMORY/context.md`, `MEMORY/design.md`, `MEMORY/progress.md` y `MEMORY/decisions.md`.
2. Identificar la etapa y el pendiente a atacar.
3. Escribir en `MEMORY/progress.md` un plan de máximo 5 líneas.

### Después de cada cambio relevante

1. Actualizar `MEMORY/progress.md`:
   - estado actual,
   - etapa marcada,
   - pendientes,
   - errores encontrados y solución,
   - traspaso.
2. Si se tomó una decisión de arquitectura, seguridad, negocio o despliegue, agregar entrada en `MEMORY/decisions.md`.
3. Si cambió el alcance del producto, actualizar `MEMORY/context.md`.
4. Si cambió la arquitectura o el diseño técnico, actualizar `MEMORY/design.md`.
5. Usar la fecha real (`2026-11-30` o la del día de la edición). No inventar fechas.

### Reglas de escritura

- `decisions.md` **nunca se borra**: si una decisión cambia, se agrega una entrada nueva que reemplaza a la anterior.
- `context.md` cambia poco: solo alcance, usuarios, fases, arquitectura objetivo y riesgos de dominio.
- `design.md` describe la arquitectura técnica y los contratos entre módulos.
- `progress.md` cambia seguido: es el tablero operativo.

---

## 14. Definition of Done

Un cambio está terminado cuando:

- [ ] El código compila: `python -m compileall -q core ui main.py`.
- [ ] La app arranca con `AUTOMATICPLANT_AUTH=0`.
- [ ] El flujo tocado se probó manualmente o con script.
- [ ] Si toca exportación, se generó un `.xlsx` y se abrió/verificó.
- [ ] No se agregaron secretos ni rutas absolutas.
- [ ] No se editaron artefactos de `build/`.
- [ ] Se actualizó `MEMORY/progress.md`.
- [ ] Si hubo decisión, se actualizó `MEMORY/decisions.md`.
- [ ] El cambio no rompe secciones existentes ni el esquema `.apjson`.
- [ ] Las 2 secciones fijas siguen presentes y no eliminables.

---

## 15. Comandos rápidos

```powershell
# Arranque normal
.\.venv\Scripts\python.exe main.py

# Arranque sin Supabase (desarrollo local)
$env:AUTOMATICPLANT_AUTH="0"; .\.venv\Scripts\python.exe main.py

# Compilación
.\.venv\Scripts\python.exe -m compileall -q core ui main.py tools

# Golden de cálculo contra el libro del cliente
.\.venv\Scripts\python.exe tools\test_calc_golden.py

# Cobertura PDF por ítem (fixture sintético)
.\.venv\Scripts\python.exe tools\test_pdf_coverage.py

# Secciones fijas y migración de proyectos legados
.\.venv\Scripts\python.exe tools\test_fixed_sections.py

# Contrato y orden del resumen oficial
.\.venv\Scripts\python.exe tools\test_export_header.py

# Smoke test de exportación
.\.venv\Scripts\python.exe tools\test_export_sections.py

# Inspección de un Excel
.\.venv\Scripts\python.exe diagnostico.py

# Debug de un PDF
.\.venv\Scripts\python.exe debug_pdf.py "ruta\al\archivo.pdf"
```

---

## 16. Prioridad estratégica

Orden acordado para la evolución:

1. **Seguridad primero:** no tiene sentido automatizar u optimizar sobre una base que puede distribuir secretos o validar permisos solo en cliente.
2. **Automatización después:** tests, validación de plantillas, build reproducible y CI.
3. **Optimización al final:** rendimiento, caché, hilos y observabilidad, con métricas.

Cada etapa debe dejar el sistema **más seguro, más repetible y más rápido**, no solo más grande.
