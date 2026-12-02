# Progreso

> Tablero operativo. Se actualiza antes de empezar una etapa y después de cada cambio relevante.
> Última actualización: **2026-12-01**

## Estado actual (2026-12-01)

La **V1.0** está funcional como aplicación de escritorio: login Supabase, creación de proyecto, carga de PDF, catálogos Excel, secciones dinámicas, cálculo AIU/financiación y exportación Excel con plantillas reales. La build Nuitka existe en `build/` y `AutomaticPlant/build/`.

Hoy se creó la **línea base documental** (`AGENTS.md` y `MEMORY/`) y se corrigió el bug de “Site Work en blanco” por colisión de `item_id` (IDs seguros, reparación de proyectos legados y guard de UI). El resto del código funcional sigue igual.

### V1.1 en curso — motor de cálculo validado (2026-11-30)

- Se creó `core/calc_engine.py` como motor puro (sin UI ni Excel): `calc_item`, `calc_section`, `allocate_overheads`, `build_bid_schedule`.
- Se creó `tools/golden_extract.py`, que extrae el golden desde el libro real a `tools/golden/hato_rincon.json`.
- Se creó `tools/test_calc_golden.py`: **PASS**. Reproduce las 15 secciones, el Base Bid `767,271.84` y el total general `1,663,934.60` del libro.
- El motor soporta `final_override` por ítem (precio final manual) además de la cadena CD → AIU (`ROUNDUP`) → financiación → TRM.
- `core/calculator.py` pasó a ser un adaptador que delega en `calc_engine`. La UI y el exportador ya usan el motor sin cambiar el layout del Excel.
- Parser del PDF corregido: soporta precios con separador de miles (`1,234.56`), formato ES (`1.234,56`) y enteros. Extracción: **1.160 ítems** (antes 1.072), recuperando los 88 precios con miles.
- El caché del PDF ahora guarda versión del parser (`PARSE_VERSION=2`) y se invalida si el PDF cambia después de generarse. Los cachés viejos con formato de lista se descartan.
- Diagnóstico del PDF `DATABASEPANAMA.pdf` (1214 páginas): la base tarifaria completa está en las páginas 3–45; el resto son análisis de precios unitarios. El tope de 55 páginas no pierde cobertura.

### V1.1 — cobertura PDF por ítem (2026-12-01)

- Se creó `core/pdf_coverage.py` con funciones puras: `score_match`, `match_template_item` y `check_section_coverage`.
- Cada ítem plantilla devuelve `found`, `price`, `page`, `match_score` y `description_matched`.
- La búsqueda no usa `search_best`: ese filtro exige todas las palabras y ocultaría falsos positivos. La cobertura puntúa todos los candidatos y expone los débiles con `match_score` bajo (`MATCH_SCORE_THRESHOLD = 0.75`).
- Se creó el fixture sintético `tools/fixtures/coverage_sample.pdf` (20 filas, precios US/ES/enteros) y su generador reproducible.
- Se creó `tools/test_pdf_coverage.py`: **7 tests OK**, valida ambas secciones fijas, formatos de precio, falso positivo visible y ausencia real de match. No usa el PDF del cliente.
- Verificación adicional contra el PDF local `data/DATABASEPANAMA.pdf` (no versionado, 1.160 ítems): Clearing 4/4 y Site Work 5/5 con `found=True`; el ítem “SUBBASE GRANULAR” salió con score **0.40** (“MATERIAL SELECTO O SUBBASE 0.10 M @ 0.15 M”), es decir, un falso positivo señalado para revisión. El test automático no depende de este PDF.

### V1.1 — secciones fijas obligatorias (2026-12-01)

- `core/project_state.py` ahora define `FIXED_SECTIONS`, `FIXED_SECTION_IDS` y `FIXED_SECTION_LABELS`; `DEFAULT_SECTIONS` contiene solo las 2 fijas.
- Nuevo `reset_sections(selected_labels, bid_names)`: las fijas siempre van a `Base Bid`, las variables se reparten round-robin y se deduplican por label.
- Nuevo `ensure_fixed_sections()`: al cargar un `.apjson` legado agrega las fijas faltantes sin duplicar.
- `remove_section()` devuelve `False` para secciones `locked`; el sidebar ya ocultaba el botón y la UI avisa si se intenta.
- “Nuevo Proyecto” muestra las fijas preseleccionadas, deshabilitadas y rotuladas “(fija)”; `_confirm` las incluye siempre.
- `load_templates_from_pdf()` usa `FIXED_SECTION_IDS` en vez de `sections[:2]`.
- Se creó `tools/test_fixed_sections.py`: **9 tests OK** (defaults, reset, BID Options, deduplicación, bloqueo, eliminación variable, migración legada, guardado/carga y carga de plantillas).
- Verificado: `test_fixed_sections.py`, `test_pdf_coverage.py`, `test_calc_golden.py` y `compileall` en verde. Arranque manual de la UI **no verificado**.

### V1.1 — secciones sin PDF (2026-12-01)

- Se quitó el bloqueo de `MainWindow._show_section`: una sección se abre aunque no haya PDF.
- `SectionView` muestra un aviso ámbar cuando la base de costos no está cargada.
- La búsqueda ya combinaba PDF + catálogos; ahora el flujo de catálogos (APUS/Base de Datos) queda usable sin PDF.
- Verificado con `compileall`, `test_fixed_sections.py` y `test_export_sections.py`. La interacción manual de búsqueda sin PDF **no verificado**.

### V1.1 — contrato y orden configurables (2026-12-01)

- `ProjectState` agrega `contract_number` y `order_ref`; se guardan y cargan en `.apjson` con defaults `W9127826SA002` / `SBA27001`.
- `_build_resumen_oficial` usa esos campos y cae al default si están vacíos.
- `ParamsDialog` permite editarlos y `MainWindow._open_params` los aplica junto con AIU/financiación.
- Se creó `tools/test_export_header.py`: **4 tests OK** (defaults, override, fallback y persistencia). El export smoke conserva F1/F2 históricos.
- Falta que negocio confirme el contrato/orden correctos por proyecto; la app ya no exige tocar código para cambiarlos.

### V1.1 — errores de exportación visibles (2026-12-01)

- `core/excel_template_manager.py`: los fallos al copiar anchos, altos, merges, estilos y vista de hoja ahora se cuentan y se registran con `logging.warning`; se corrigió la copia de `sheet_view`, que antes fallaba en silencio (`property has no setter`).
- `core/excel_exporter.py`: los 3 fallbacks a hoja genérica (catálogo, plantilla Hato Rincón y MAT CAMPAMENT) registran la sección y la plantilla que fallaron.
- Verificado: `test_export_sections.py` genera las 6 hojas sin el `AttributeError` previo; `test_calc_golden.py` PASS; `compileall` OK.

### V1.1 — exportación sin congelar la UI (2026-12-01)

- `MainWindow._export_excel` ejecuta `export_to_excel` en un hilo `daemon`, muestra “⏳ Exportando Excel...” en la barra superior y vuelve al hilo de Tk con `after` para el mensaje final.
- Un flag `_exporting` evita dobles clics y exportaciones concurrentes.
- Si la ventana se cierra durante la exportación, el callback se descarta sin romper.
- Verificado solo con `compileall` e import del módulo. La exportación real desde la UI **no verificada** manualmente.

### 2026-12-02 — `data/` fuera del repositorio

- `git rm -r --cached data` y `data/` agregado a `.gitignore`; los 6 archivos siguen locales.
- El historial anterior conserva esos archivos; no se reescribió historia.
- **Riesgo:** un clon nuevo no trae plantillas ni catálogos. Hay que definir instalador o entrega controlada de `data/`.

## Etapas

- [x] **0. Línea base V1.0** — commit `03502fc` (2026-11-30)
- [x] **1. Contexto y documentación operativa** (2026-11-30)
- [ ] **2. Endurecimiento de seguridad**
- [ ] **3. Automatización y pruebas** — en curso: motor de cálculo + golden test (2026-11-30)
- [ ] **4. Optimización de rendimiento**
- [ ] **5. Release reproducible**
- [ ] **6. Evolución funcional**

## Pendientes

### Seguridad

1. Sacar `.env` de `build/main.dist/` y `AutomaticPlant/build/main.dist/`; definir configuración en runtime.
2. Verificar que solo se distribuya la `anon key` y nunca `service_role` ni JWT secret.
3. Implementar refresh de token, expiración proactiva y logout real en `core/auth_service.py` y `ui/login_window.py`.
4. Mover la validación de membresía a servidor o a un entitlement firmado; hoy es evitable desde el cliente.
5. Documentar y revisar RLS de `memberships` y futuras tablas.
6. Validar rutas y entradas de PDF/XLSX; evitar escrituras fuera de `data/` o del destino elegido.
7. Agregar chequeo de secretos en pre-commit/CI.

### Calidad y automatización

8. Crear tests de exportación por tipo de sección y golden files para las 3 hojas canónicas. **Parcial 2026-11-30:** golden de cálculo PASS y smoke de exportación; falta golden por hoja canónica.
9. Validar plantillas y catálogos antes de exportar, con mensaje claro si falta un archivo.
10. Versionar un script de build Nuitka reproducible.
11. Configurar CI: compilación, tests, export de humo y chequeo de secretos.
12. Reemplazar `except Exception: pass` por logging y errores visibles. **Parcial 2026-12-01:** `core/excel_template_manager.py` y los fallbacks de `core/excel_exporter.py` ya registran con `logging.warning(..., exc_info=True)`; faltan los `except` de la UI.

### Bugs y deuda técnica

13. ~~Corregir colisión de `item_id` en `core/project_state.py`.~~ **Resuelto 2026-11-30**: IDs seguros en `add_item`, reparación `ensure_unique_item_ids()` al cargar y al abrir sección, y guard para que la sección no quede en blanco.
14. ~~Alinear las secciones fijas con el requisito del cliente.~~ **Resuelto 2026-12-01:** `FIXED_SECTIONS`, `reset_sections()`, fijas bloqueadas y no desmarcables, migración `ensure_fixed_sections()` y `tools/test_fixed_sections.py` (9 tests).
15. Implementar o eliminar los botones “Bidding Schedule” y “Breakdown” del sidebar.
16. ~~Permitir trabajar con catálogos Excel aunque no haya PDF.~~ **Resuelto 2026-12-01:** la sección abre sin PDF, el panel avisa y la búsqueda combina catálogos APUS/Base de Datos; el PDF solo aporta sus ítems.
17. ~~Mover contrato/orden del resumen oficial a configuración del proyecto.~~ **Parcial 2026-12-01:** `ProjectState.contract_number` y `order_ref` editables en Parámetros, persistidos y usados por el exportador; defaults históricos intactos. Falta confirmar el valor contractual definitivo.
18. Unificar el cálculo de totales entre `Calculator`, `section_view` y `excel_exporter` para Personal, Equipos, Transporte, Maquinaria y Material Obra Civil. **Parcial 2026-11-30:** los esquemas genéricos ya pasan por `calc_engine`; los esquemas especiales siguen con sus campos propios.
19. Eliminar módulos duplicados (`ui/views/sidebar.py`, `ui/widgets/dashboard_view.py`, `ui/widgets/project_state.py`) y carpetas basura `{core,ui...}`.
20. Reemplazar el ruteo de secciones por `label` por una clave explícita de plantilla.

### Optimización

21. ~~Exportar en hilo con progreso para no congelar la UI.~~ **Resuelto 2026-12-01:** `_export_excel` corre `export_to_excel` en un hilo, muestra “Exportando…” y vuelve al hilo de Tk con `after`; falta probarlo manualmente.
22. Cachear plantillas Excel y evitar `load_workbook` repetido en `copy_sheet_from_template`.
23. ~~Invalidar el caché del PDF por `mtime` o hash.~~ **Resuelto 2026-11-30:** el caché guarda `version` del parser y se invalida por `mtime` del PDF; los cachés viejos tipo lista se descartan.
24. Medir y documentar tiempos de arranque, búsqueda y exportación.
25. Evaluar carga diferida de catálogos.

## Plan de la etapa en curso

**Etapa 3 — Automatización y pruebas (V1.1, Fase 1)**

1. [x] Extraer el golden del libro real (`tools/golden/hato_rincon.json`).
2. [x] Crear el motor puro `core/calc_engine.py` y validarlo contra el golden (PASS).
3. [x] Conectar el motor a la UI y al exportador sin cambiar el layout del Excel (`Calculator` delega en `calc_engine`).
4. [x] Corregir el parser del PDF: precios con separador de miles, formato ES y caché versionado.
5. [x] Extraer cobertura/precio del PDF por ítem y validar las 2 secciones fijas. **2026-12-01:** funciones puras + fixture sintético + 7 tests OK; corrida ad-hoc contra el PDF real local: 4/4 Clearing, 5/5 Site Work, con “SUBBASE GRANULAR” en score 0.40 para revisión.

**Etapa 2 — Endurecimiento de seguridad (pendiente de retomar)**

1. Inventariar todos los archivos que contienen configuración o credenciales (`.env`, builds, docs).
2. Sacar `.env` del build y definir cómo se inyecta la configuración al ejecutable.
3. Documentar el modelo de amenazas actual: cliente, Supabase, RLS, membresía y distribución.
4. Implementar refresh/logout/expiración de sesión con manejo de errores visible.
5. Diseñar el enforcement server-side de membresía y registrar la decisión antes de codificarlo.

## Bloqueos

- **Contrato y orden del resumen oficial:** confirmar si `W9127826SA002` y `SBA27001` son fijos para todos los proyectos o deben ser configurables. Responsable: negocio/cliente. **Parcial 2026-12-01:** ya son configurables por proyecto (`contract_number`, `order_ref`) con esos valores como defaults; falta confirmar cuál es el valor correcto.
- **Regla de redondeo oficial:** confirmar si AIU se redondea con `ROUNDUP`, a 2 decimales o a 4. Responsable: negocio.
- **Alcance del PDF:** ~~confirmar si el PDF es obligatorio~~ **Resuelto 2026-12-01:** el PDF no es requisito para abrir/editar secciones; los catálogos Excel son fuente alternativa. El PDF sigue siendo la fuente principal para las plantillas.
- **Distribución del ejecutable:** confirmar si el `.env` del build es intencional y quién recibe la app. Responsable: negocio/desarrollo.
- **Fuente de verdad de totales:** confirmar si Personal/Equipos/Transporte deben alimentar `Calculator` o mantener su propio subtotal. Responsable: negocio.

## Errores

- **Error:** sección “Site Work” en blanco (sin encabezado, buscador ni ítems), mientras el Excel exporta sus datos correctamente.
  **Causa:** colisión de `item_id`. `add_item` usaba `len(items)` como consecutivo; al borrar un ítem intermedio y agregar otro (o al recargar el PDF y reinsertar una plantilla borrada), dos ítems quedaban con el mismo `item_id`. `SectionView._refresh_table` usaba ese ID como `iid` del `Treeview` y Tk lanzaba `TclError: Item ... already exists`. La excepción ocurría dentro del constructor, antes de que `_show_section` hiciera el `grid()`, por eso la sección quedaba literalmente vacía. El Excel no fallaba porque el estado y los datos estaban intactos.
  **Solución aplicada 2026-11-30:**
  - `core/project_state.py`: `add_item` genera un ID único comprobando los IDs existentes; `ensure_unique_item_ids()` repara duplicados/vacíos y se ejecuta al cargar un `.apjson` y al abrir una sección.
  - `ui/views/section_view.py`: `_refresh_table` convierte `unit_cost`/`quantity` a `float` de forma segura y, si algo falla, muestra el error en la propia sección en lugar de dejarla en blanco.
  - `ui/main_window.py`: `_show_section` valida que la sección exista y captura errores al crear la vista, mostrando un mensaje y volviendo al dashboard.
  **Verificado:** repro `borrar intermedio + agregar` produce IDs únicos; proyecto legado con duplicados se repara al cargar; `Treeview` inserta sin `TclError`; `compileall` OK.

- **Comportamiento:** el sidebar muestra 2 secciones al iniciar, pero `ProjectState` tiene 5.
  **Causa:** las 2 del sidebar (`Clearing & Grubbing`, `Site Work`) son las **fijas por requisito del cliente**, así que el sidebar es correcto. `ProjectState.DEFAULT_SECTIONS` precarga además 3 variables de referencia (`Vertical Construction`, `Design After Award`, `Interiors Package`), y el diálogo “Nuevo Proyecto” hoy permite desmarcar las fijas.
  **Solución aplicada 2026-12-01:** `FIXED_SECTIONS` + `DEFAULT_SECTIONS` solo con las 2 fijas; “Nuevo Proyecto” las fuerza y bloquea; `reset_sections()`/`ensure_fixed_sections()` mantienen la regla. Ver `tools/test_fixed_sections.py`.

- **Error:** los botones “Bidding Schedule” y “Breakdown” no responden.
  **Causa:** `MainWindow._navigate` no maneja los targets `bidding_schedule` ni `breakdown`.
  **Solución:** pendiente. Implementar las vistas o quitar los botones.

- **Error:** no se puede abrir una sección sin PDF cargado.
  **Causa:** `_show_section` exige `pdf_engine.is_loaded()` incluso si hay catálogos Excel.
  **Solución aplicada 2026-12-01:** se quitó el bloqueo en `_show_section`; `SectionView` avisa cuando no hay PDF y la búsqueda sigue usando catálogos APUS/Base de Datos.

- **Error:** el resumen oficial muestra contrato y orden fijos.
  **Causa:** valores hardcodeados en `_build_resumen_oficial`.
  **Solución aplicada 2026-12-01:** `ProjectState.contract_number` y `order_ref` editables en Parámetros; el exportador los usa y cae a los defaults si están vacíos. Ver `tools/test_export_header.py`.

- **Error:** el build incluye un `.env`.
  **Causa:** el artefacto se generó copiando la carpeta del proyecto.
  **Solución:** pendiente. Excluir `.env` del build y documentar la configuración de runtime.

- **Error:** DBA falla si no existe la plantilla de Summit.
  **Causa:** `_build_dba_sheet` lanza `FileNotFoundError`.
  **Solución:** documentado. Agregar validación previa y mensaje accionable.

- **Rareza del libro (no es bug del motor):** la hoja `1.0 BBclearing&grubbing ` usa tasa 1% hardcodeada, mientras `2.0 BB Site Work` y `3.0Vertical constr` usan 1.5% del `3. RESUMEN`.
  **Impacto:** el golden guarda `loan_rate` por ítem. La app seguirá usando la tasa del proyecto; esto solo sirve para reproducir el libro histórico.

- **Rareza del libro (no es bug del motor):** el ítem 2.4.1.3 (fila 36 de Vertical) tiene `VR FINAL = F/O2`, sin AIU ni financiación.
  **Solución:** `calc_engine.calc_item` acepta `final_override`; el golden extrae el valor del libro como override. Es también la base para la edición manual del precio final.

- **Rareza del libro (no es bug del motor):** la suma de equipos se aplica una sola vez por bid option (`E9=pool*O7`, `E18=pool*O16`, `E28=pool*O26`), no en cada fila.
  **Solución:** `allocate_overheads` calcula el peso del grupo completo (incluye filas sin línea de equipo, como Electrical en BO2) y reparte el pool entre las filas de equipo del grupo.

- **Error:** el parser del PDF perdía ítems con precios de miles (`1,234.56`).
  **Causa:** el precio se convertía con `replace(',', '.')`, produciendo `1.234.56` y descartando la línea. También se perdían líneas por un regex que solo aceptaba un separador decimal.
  **Solución aplicada 2026-11-30:** `core/pdf_engine.py` usa `_parse_precio()` (formato US, ES y enteros) y un regex que acepta varios separadores. Resultado: **1.160 ítems** extraídos frente a 1.072 anteriores; los 88 precios con miles se recuperan.
  **Verificado:** prueba unitaria de `_parse_precio` con 7 formatos; extracción real y recarga desde caché dan 1.160; `compileall` OK.

## Traspaso

- **Hecho:** contexto completo del código, arquitectura actual, flujo de datos, ruteo Excel, deuda técnica y hoja de ruta hacia Seguridad/Automatización/Optimización. Corregido el bug de “Site Work en blanco” por colisión de `item_id` (IDs seguros + reparación de proyectos legados + guard de UI). Creado el motor puro `core/calc_engine.py`, el extractor `tools/golden_extract.py` y el test `tools/test_calc_golden.py`; el motor reproduce el libro (Base Bid y total general exactos). `Calculator` ahora delega en el motor, por lo que UI y exportador ya lo usan sin cambiar el layout. Parser del PDF corregido (1.160 ítems) con caché versionado e invalidación por `mtime`.
- **Mal o pendiente:** en la corrida real el único punto débil de cobertura es “SUBBASE GRANULAR” con score 0.40, que requiere revisar el hint o el ítem; los esquemas especiales (Personal, Equipos, Transporte, Maquinaria, Material Obra Civil) todavía tienen sus propios totales; no hay tests en CI; el build sigue conteniendo `.env`; la validación de membresía sigue en cliente; faltan los botones “Bidding Schedule” y “Breakdown”.
- **Siguiente paso:** ajustar el hint de “SUBBASE GRANULAR” o aceptar el candidato tras revisión, y luego unificar los totales de los esquemas especiales. La Etapa 2 (seguridad) queda pendiente de retomar después.
