# Decisiones

> Diario de decisiones. Nunca se borra: si una decisión cambia, se agrega una entrada nueva que reemplaza a la anterior.
> Fechas reales, no inventadas.

## 2026-11-30

- **Stack de escritorio:** se mantiene Python + CustomTkinter como aplicación Windows de escritorio. Motivo: el flujo actual ya funciona, el cliente trabaja con archivos locales y el costo de migrar a web es alto. Descartado para esta etapa: reescritura web/Electron, porque retrasaría la estabilización y el endurecimiento.

- **Identidad:** se mantiene Supabase Auth + tabla `memberships` como fuente de autenticación y control de acceso. Motivo: ya está implementado, evita operar un backend propio y permite RLS. Descartado para esta etapa: login local con licencia firmada y backend de autenticación propio.

- **Fuente de costos:** se mantienen el PDF de “Base de Datos de Costos Directos” y los catálogos Excel (`APUSPLANT.xlsx`, `BDPLANT.xlsx`) como fuentes de precio. Motivo: son los insumos reales del negocio y ya están integrados. Descartado: base de datos de precios embebida o hardcodeada.

- **Salida contractual:** el Excel es el entregable oficial y debe conservar las plantillas del cliente. Motivo: el formato es parte del contrato/licitación. Descartado: generar un Excel solo con estilos propios o exportar CSV/PDF como reemplazo.

- **Ruteo de secciones:** se mantiene el ruteo actual por `label` en `core/excel_exporter.py` para no romper la V1.0. Motivo: funciona con las secciones existentes. Descartado por ahora: migrar de inmediato a una clave explícita de plantilla. **Deuda:** el ruteo por label es frágil y debe reemplazarse cuando se agreguen secciones.

- **Modelo financiero:** se mantiene la fórmula actual `CD + AIU + financiación`, con parámetros por proyecto. Motivo: es la regla de negocio vigente. Descartado: cambiar la fórmula sin confirmación del negocio. **Pendiente:** unificar redondeos y totales entre UI y Excel.

- **Secciones fijas vs. variables:** toda licitación parte **siempre** de `Clearing & Grubbing` (1.0) y `Site Work` (2.0); son fijas, no se eliminan y no deben poder desmarcarse. Las demás secciones (Vertical Construction, Design After Award, Interiors Package, APUS, Base de Datos, DBA, Personal, Equipos, etc.) son variables y se eligen por proyecto. Motivo: es requisito explícito del cliente; las dos primeras son comunes a todas las licitaciones. Descartado: tratar las 5 secciones de `DEFAULT_SECTIONS` como obligatorias. **Deuda:** el diálogo “Nuevo Proyecto” hoy permite desmarcar las fijas y `ProjectState` precarga 3 variables de referencia. **Actualizado 2026-12-01:** resuelto; ver “Secciones fijas obligatorias”.

- **Memoria del proyecto:** `AGENTS.md` + `MEMORY/context.md`, `design.md`, `progress.md` y `decisions.md` son la fuente de contexto para agentes y personas. Motivo: evitar que cada sesión redescubra la arquitectura y las reglas. Descartado: documentación dispersa solo en comentarios o en la cabeza del desarrollador.

- **Postura de seguridad:** la `anon key` es pública; `service_role`, JWT secret y contraseñas nunca van al cliente. Motivo: es el modelo de Supabase y evita escalamiento de privilegios. Descartado: embeber claves administrativas “para simplificar”.

- **Frontera de seguridad:** se reconoce que la validación de membresía actual es del lado cliente y **no** es una frontera de seguridad suficiente. Motivo: el ejecutable puede modificarse o el flujo puede saltarse. Descartado: asumir que el login local protege el producto. **Decisión futura:** mover el enforcement a servidor o a un entitlement firmado.

- **Build:** `build/` y `AutomaticPlant/build/` son artefactos generados y no se editan a mano. Motivo: cualquier cambio manual se pierde en la próxima compilación. Descartado: parchear el ejecutable o los archivos de `main.dist` directamente.

- **Prioridad de evolución:** primero **Seguridad**, luego **Automatización**, después **Optimización**. Motivo: no tiene sentido automatizar u optimizar sobre una base que puede distribuir secretos o validar permisos solo en cliente. Descartado: optimizar rendimiento antes de cerrar brechas de seguridad.

- **Plantillas:** `data/` es la única fuente de verdad de plantillas y catálogos. Motivo: el exportador y los tests deben apuntar al mismo lugar. Descartado: copias por proyecto o plantillas embebidas en el código.

- **Errores:** los errores esperados se muestran al usuario y los inesperados se registran; no se permite `except Exception: pass` en código nuevo. Motivo: los fallos silenciosos de exportación son peligrosos en un entregable contractual. Descartado: mantener el silencio actual como práctica.

- **Identidad de ítems:** `item_id` se genera con un consecutivo que comprueba los IDs existentes, y `ProjectState.ensure_unique_item_ids()` repara duplicados en proyectos legados al cargar el `.apjson` o al abrir la sección. Motivo: un ID duplicado se usa como `iid` del `Treeview` y dejaba la sección completamente en blanco (`TclError: Item ... already exists`), aunque los datos siguieran intactos y el Excel exportara. Descartado: UUID aleatorio (rompe el formato legible y los `catalog_link_key` existentes) y renumerar todos los ítems (rompe enlaces de sincronización). Se conservan los IDs válidos y solo se renombra el duplicado.

## 2026-11-30 — V1.1 motor de cálculo

- **Motor único:** el cálculo de negocio vive en `core/calc_engine.py` como funciones puras (`calc_item`, `calc_section`, `allocate_overheads`, `build_bid_schedule`). Motivo: hoy `Calculator`, `section_view` y `excel_exporter` calculan por separado y pueden descuadrar. Descartado: seguir agregando fórmulas en la UI o en el exportador.

- **Golden file en dos capas:** la capa 1 valida fórmulas con los `E` del propio libro (`H, J, M, N, O, O4, K` exactos); la capa 2 validará cobertura y precio contra el PDF, sin comparar contra el libro. Motivo: separar “el motor reproduce la aritmética del cliente” de “el precio unitario viene del PDF”. Test actual: `tools/test_calc_golden.py` → **PASS**.

- **Precio unitario E:** sigue viniendo del PDF del cliente (base Panamá). Se elimina el nivel APUS de la app. El override manual del precio final tiene prioridad y se modela con `final_override` por ítem. Motivo: el PDF es la fuente contractual y el usuario necesita corregir casos puntuales.

- **%CD y parámetros:** `%CD` global 0.5 (`project.fin_pct`), sin `%CD` por ítem. TRM = 1.0 y AIU se lee de `project.aiu_pct`; no se hardcodea en el motor. Motivo: mantener el comportamiento vigente y una sola fuente de parámetros.

- **Indirectos:** los pools de Personal, Diseño, Administración, Campamento, Equipos y Transporte se prorratean por participación de materiales, igual que el `3. RESUMEN` del libro. En Fase 1 entran como entrada explícita; calcularlos desde sus secciones es Fase 2. Motivo: reproducir el modelo del cliente sin rehacer todavía las hojas de origen.

- **Equipos por bid option:** el pool de equipos se aplica una sola vez por grupo de bid option y se reparte entre las líneas de equipo del grupo. El peso del grupo incluye todas sus filas, aunque algunas no lleven equipo. Motivo: así lo hace el libro (`E9=pool*O7`, `E18=pool*O16`, `E28=pool*O26`) y evita duplicar el pool.

- **Excel intacto:** esta fase no toca `core/excel_exporter.py` ni la UI. El golden y el motor conviven con el exportador actual hasta que la conexión se pruebe por separado. Motivo: el Excel de hoy cumple al 100% con el cliente y no se puede romper.

## 2026-11-30 — V1.1 integración del motor y parser

- **Conexión del motor:** `core/calculator.py` pasa a ser un adaptador delgado que delega en `core/calc_engine.py`. La UI (`section_view`, dashboard) y el exportador siguen llamando a `Calculator`, pero ya calculan con el motor. Motivo: un solo origen de verdad sin reescribir a la vez la UI y el exportador. Descartado: duplicar la fórmula nueva en cada módulo.

- **Layout del Excel:** no se modifica `core/excel_exporter.py`. Los nombres de hoja, columnas, estilos y estructura quedan iguales; solo cambian los valores de AIU al pasar a `ROUNDUP`, que es lo que ya hacían las hojas de sección exportadas. Motivo: el Excel es entregable contractual y la conformidad estructural no se toca.

- **Redondeo AIU resuelto:** se adopta `ROUNDUP` a entero, como en las tres hojas del libro del cliente. Reemplaza la duda abierta del 2026-11-30. Motivo: el golden demuestra que el libro usa `ROUNDUP` en Clearing, Site Work y Vertical; `Calculator` redondeaba a 4 decimales y descuadraba contra la hoja exportada. Descartado: mantener dos redondeos distintos.

- **Formato de precios del PDF:** `core/pdf_engine.py` acepta formato US (`1,234.56`), ES (`1.234,56`) y enteros. El separador decimal es el último que aparece. Motivo: el 88% de las líneas perdidas eran precios con separador de miles. Descartado: asumir un solo formato y descartar la línea.

- **Caché del PDF:** el caché guarda `version` del parser y se invalida si el PDF es más nuevo que el caché. Los cachés viejos con formato de lista se descartan y se re-extrae. Motivo: un cambio de parser no puede quedar oculto por un caché viejo. Descartado: borrar el caché manualmente en cada actualización.

## 2026-12-02 — `data/` deja de versionarse

- **Datos locales, no repo:** se dejó de trackear `data/` (`git rm -r --cached data`) y se agregó `data/` a `.gitignore`. Los archivos siguen en el disco del desarrollador y en el historial anterior. Motivo: son plantillas/catálogos de cliente y `last_project.json` local; no deben viajar en el repo. Descartado: purgar el historial, porque reescribe hashes y requiere force-push. Consecuencia: un clon nuevo no trae las plantillas y debe recibirlas por instalador o copia controlada; sin `data/APUSPLANT.xlsx`, `data/BDPLANT.xlsx` y las plantillas Hato Rincón/Summit la app no exporta igual.

- **Exportar sin bloquear Tk:** la exportación se ejecuta en un hilo y el resultado se entrega con `after(0, ...)`. Motivo: `openpyxl` puede tardar y congelaba la ventana. Descartado: barra de progreso granular, porque el exportador no reporta avance interno; el estado es indeterminado (“Exportando…”). Riesgo aceptado: si el usuario edita mientras exporta, el archivo puede reflejar un estado intermedio; se mitiga con el flag `_exporting` y el hábito de exportar al final.

## 2026-12-01 — Contrato y orden configurables

- **Datos contractuales en el proyecto:** `contract_number` y `order_ref` pasan de constantes del exportador a campos de `ProjectState`, editables en “Parámetros” y persistidos en `.apjson`. Motivo: el resumen oficial no debe exigir tocar código ni recompilar para cambiar de contrato. Descartado: hardcodear el valor del libro (`W9127826SA003`/`SBH25002`), porque no está confirmado que aplique a todos los proyectos. Los defaults siguen siendo `W9127826SA002`/`SBA27001` para no alterar exportaciones existentes.

## 2026-12-01 — Secciones sin PDF

- **PDF no obligatorio para editar:** una sección se abre aunque `PDFEngine` no tenga ítems. Motivo: los catálogos `APUSPLANT.xlsx` y `BDPLANT.xlsx` ya alcanzan para presupuestar y el bloqueo impedía un flujo válido. Descartado: mantener el PDF como requisito duro. Consecuencia: `SectionView` muestra un aviso y la búsqueda simplemente omite los resultados del PDF; las plantillas se siguen cargando solo cuando hay PDF.

## 2026-12-01 — Secciones fijas obligatorias

- **Modelo de secciones:** `ProjectState` ya no precarga variables. `DEFAULT_SECTIONS` contiene solo `Clearing & Grubbing` (1.0) y `Site Work` (2.0), ambas `locked=True`. Motivo: son requisito del cliente y deben existir en toda licitación. Descartado: dejar 3 variables “de referencia” que el usuario podía confundir con obligatorias.

- **Creación de proyecto:** `reset_sections()` es la única vía para armar la lista al confirmar “Nuevo Proyecto”: fijas primero, siempre en `Base Bid`, luego variables deduplicadas por label y repartidas round-robin entre los BID Options. Motivo: una sola fuente de verdad evita que la UI y `ProjectState` diverjan. Descartado: repetir la lógica de reparto en `main_window`.

- **Migración:** `load()` llama a `ensure_fixed_sections()` después de leer el `.apjson`. Motivo: proyectos guardados con la versión anterior pueden no tener las fijas y romper el flujo obligatorio. Descartado: rechazar proyectos legados o pedir al usuario que los recree.

- **Bloqueo:** `remove_section()` devuelve `False` si `locked`; la UI conserva su aviso. Motivo: el candado debe vivir en el dominio, no solo en el botón del sidebar.

## 2026-12-01 — Cobertura PDF por ítem

- **Búsqueda propia en vez de `search_best`:** `core/pdf_coverage.py` puntúa todos los ítems del PDF y no reutiliza `search_best`. Motivo: `search_best` exige que todas las palabras del hint estén presentes, por lo que un falso positivo parcial desaparece en vez de marcarse. Descartado: confiar en un único resultado booleano. La consecuencia es que `found=True` solo indica “hay algún candidato con solapamiento”; la confianza real la da `match_score`.

- **Score y umbral:** `match_score = 0.7 * cobertura_palabras + 0.3 * similitud_secuencia`, con bonus de `+0.1` si el hint completo aparece como frase; se recortan stopwords y se ignoran tildes/mayúsculas. `MATCH_SCORE_THRESHOLD = 0.75` separa un match confiable de uno débil. Motivo: un score bajo debe quedar visible para revisión manual, no ocultarse. Descartado: descartar candidatos parciales.

- **Fixture sintético:** `tools/fixtures/coverage_sample.pdf` tiene 20 filas inventadas con precios US (`1,234.56`), ES (`1.234,56`) y enteros. Se genera con `tools/fixtures/make_coverage_pdf.py` y el test lo copia a un directorio temporal para que el caché del parser no ensucie el repo. Motivo: probar la cobertura sin depender del PDF real, que no está versionado. Estos precios **no** son precios del cliente.

- **Sección sin plantilla:** `check_section_coverage` lanza `ValueError` si el `section_id` no existe en `core/templates.py`. Motivo: un error de configuración debe ser visible, no devolver una lista vacía que parezca “sin cobertura”.

## 2026-11-30 (pendientes de confirmar)

- **Contrato y orden:** ¿`W9127826SA002` y `SBA27001` son fijos para todos los proyectos o deben configurarse por proyecto? Responsable: negocio/cliente.

- **Redondeo:** ¿AIU se redondea con `ROUNDUP` como en la plantilla de clearing, a 2 decimales o a 4 como en `Calculator`? Responsable: negocio. **Resuelto 2026-11-30 por evidencia del libro:** ver “V1.1 integración del motor y parser”.

- **PDF obligatorio:** ¿El PDF es requisito indispensable o se debe permitir presupuestar solo con los catálogos Excel? Responsable: producto.

- **Totales por sección especial:** ¿Personal, Equipos, Transporte y Maquinaria deben alimentar el total financiero del proyecto o son anexos independientes? Responsable: negocio.

- **Distribución:** ¿Quién recibe el `.exe` y cómo se actualiza? ¿Se permite un `.env` embebido o la configuración debe inyectarse? Responsable: negocio/desarrollo.

- **Membresías:** ¿Quién crea y renueva membresías? ¿Se requiere UI de administración o se mantiene el panel de Supabase? Responsable: operaciones.

- **Multi-moneda:** ¿Todos los proyectos son USD o se requiere tipo de cambio y moneda local? Responsable: negocio.

- **Auditoría:** ¿Se necesita historial de cambios por ítem y registro de exportaciones? Responsable: negocio/legal.

- **Plantillas:** ¿El cliente entrega una plantilla por tipo de sección o se pueden reutilizar las actuales para proyectos nuevos? Responsable: negocio.
