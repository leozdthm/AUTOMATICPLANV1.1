# Contexto del proyecto

> Ficha fija del proyecto. Se actualiza solo cuando cambia el alcance, los usuarios, las fases o la arquitectura objetivo.
> Última revisión: **2026-12-01**

## Qué es

**AutomaticPlant** es una aplicación de escritorio para **presupuestar obras de construcción** con el formato de licitación *Bidding Schedule / Price Breakdown* usado en Panamá y en contratos tipo USACE. Permite cargar una base de costos, armar secciones y partidas, calcular AIU y financiación, y exportar un Excel con las plantillas reales del cliente.

**Objetivo inmediato:** convertir el MVP V1.0 en una base **robusta en Seguridad, Automatización y Optimización**, sin romper el flujo actual de presupuestación ni la fidelidad de los Excel entregables.

## Usuarios y roles

- **Administrador de membresías:** gestiona usuarios, planes, estado y fecha de vencimiento en Supabase. Hoy no existe una UI de administración dentro de la app; se hace desde el panel de Supabase.
- **Presupuestador / Estimador:** usuario principal. Inicia sesión, crea el proyecto, carga el PDF de costos, agrega ítems, edita cantidades y parámetros, guarda el proyecto y exporta el Excel.
- **Revisor / Cliente licitante:** recibe el Excel exportado. No usa la aplicación.
- **Desarrollador / Agente:** mantiene el código, las plantillas, la build y la documentación.

## Fase 1 (lo que está construido hoy)

- Login con Supabase Auth y validación de membresía activa/vigente.
- Modo de desarrollo sin login mediante `AUTOMATICPLANT_AUTH=0`.
- Creación de proyecto con número, nombre, ubicación, cliente, secciones recomendadas y BID Options.
  - **Secciones fijas (requisito del cliente):** `Clearing & Grubbing` (1.0) y `Site Work` (2.0) están siempre presentes en toda licitación y no se eliminan.
  - **Secciones variables:** las demás (Vertical Construction, Design After Award, Interiors Package, APUS, Base de Datos, DBA, Personal, Equipos, Transporte, etc.) se eligen según el proyecto.
- Precarga del último proyecto desde `data/last_project.json`.
- Guardar y abrir proyectos `.apjson`.
- Carga del PDF “Base de Datos de Costos Directos” con extracción por regex, caché local y búsqueda sin tildes.
- Catálogos Excel `APUSPLANT.xlsx` y `BDPLANT.xlsx` cargados en `CostLibrary`.
- Secciones dinámicas con 10 esquemas de tabla: default, MAT CAMPAMENT, PERSONAL, EQUIPOS, TRANSPORTE, GASTOS DISEÑO, ADMINISTRACIÓN, DBA, MATERIAL OBRA CIVIL y MAQUINARIA.
- Sincronización de ítems hacia las secciones APUS y Base de Datos.
- Cálculo de costo directo, AIU, financiación y subtotal.
- Dashboard con totales y listado de secciones.
- Exportación Excel con:
  - `Bidding SCH Client`
  - `Bidding SCH Real`
  - `Breakdown`
  - una hoja por cada sección, usando plantillas reales.
- Build Windows con Nuitka (`main.exe`).
- Documentación operativa en `AGENTS.md` y `MEMORY/`.

## Fase 2 (visión, todavía no implementada)

### Seguridad robusta

- Validación de membresía y entitlements en servidor, no solo en cliente.
- Refresh de token, expiración proactiva, logout real y revocación.
- Almacenamiento seguro de sesión (keyring del sistema), nunca texto plano.
- Auditoría de accesos y cambios.
- Separación estricta de secretos: `service_role` solo en servidor.
- Build sin `.env` ni credenciales; configuración inyectada en runtime.
- Auto-update firmado y verificación de integridad.
- Endurecimiento de entrada: PDFs/XLSX no confiables, rutas validadas, sin macros ni `eval`.
- RLS revisado y políticas mínimas para todas las tablas.

### Automatización

- Suite de tests unitarios y de integración.
- Golden files por cada tipo de hoja exportada.
- Validación automática de plantillas y catálogos antes de exportar.
- CI con compilación, tests, chequeo de secretos y export de humo.
- Build reproducible y versionado.
- Script de release y auto-update.
- Ingesta y validación automatizada de nuevos catálogos APUS/Base de Datos.
- Migraciones de esquema `.apjson` cuando cambie el modelo.

### Optimización

- Exportación en hilo con progreso y cancelación.
- Caché de plantillas Excel y de catálogos.
- Invalidación de caché del PDF por `mtime`/hash.
- Carga diferida de catálogos.
- Medición de arranque, búsqueda y exportación.
- Logs estructurados y observabilidad mínima.
- Presupuesto de rendimiento documentado.

### Evolución funcional posible

- Multiusuario y proyectos en la nube.
- Historial de versiones y auditoría por proyecto.
- Plantillas administrables por el cliente.
- Multi-moneda y tipo de cambio.
- Importación masiva de ítems.
- Reportes adicionales y comparativos.

## Arquitectura objetivo (no implementar sin decisión)

La dirección deseada es separar responsabilidades sin reescribir todo de golpe:

```text
UI (CustomTkinter)
  └── Application services (casos de uso)
        ├── Domain (cálculo, reglas, validación, modelos)
        └── Infrastructure (PDF, Excel, Supabase, storage, logging)
```

Principios:

- **Dominio puro:** fórmulas, validaciones y reglas de negocio fuera de la UI y del exportador.
- **Servicios de aplicación:** crear proyecto, agregar ítem, calcular, exportar, autenticar.
- **Adaptadores:** PDF, Excel, Supabase, archivos, caché.
- **Registro explícito de plantillas:** reemplazar el ruteo por `label` por una clave o tipo declarado.
- **Configuración central:** parámetros financieros, contrato, orden, rutas y versión.
- **Modelos tipados:** dataclasses o similar para proyecto, sección e ítem.
- **Errores y logs:** un solo mecanismo, sin `except Exception: pass`.

## Fuera de alcance en esta etapa

- Versión web o móvil.
- SaaS multiempresa.
- Colaboración en tiempo real.
- Integración contable/ERP.
- Facturación electrónica.
- OCR de PDFs escaneados.
- Firma digital del documento.
- Gestión de usuarios dentro de la app (se hace en Supabase).
- Reescritura total del monolito de exportación.

## Riesgos de dominio a recordar

1. **El Excel es un entregable contractual.** Un error de fórmula, redondeo o plantilla puede afectar una licitación.
2. **AIU y financiación** deben coincidir entre la UI, el cálculo y cada hoja exportada. Hoy hay builders que calculan con campos propios.
3. **Redondeos:** el resumen usa `ROUNDUP` para AIU en la plantilla de clearing, mientras `Calculator` redondea a 4 decimales. Hay que confirmar la regla oficial.
4. **Contrato y orden** (`W9127826SA002`, `SBA27001`) están hardcodeados en el resumen oficial y deben confirmarse como fijos o configurables.
5. **DBA** usa una plantilla específica de Summit y una fórmula `qty * month_salary * months_duration`; si falta el archivo, el export falla.
6. **APUS / Base de Datos** son catálogos de costos; un cambio de precio impacta todos los proyectos.
7. **Sincronización APUS/DBA:** agregar un ítem puede duplicarlo o sumar cantidades; validar que sea el comportamiento esperado.
8. **Membresía vencida:** el acceso debe bloquearse, pero hoy la validación es del lado cliente.
9. **Moneda:** los formatos son USD; los campos “Dólar” y “Valor Dólar” deben revisarse si se usa otra moneda.
10. **Trazabilidad:** hoy no hay historial de cambios por ítem ni auditoría de quién exportó qué.
