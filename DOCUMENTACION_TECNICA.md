# Documentación Técnica

## Resumen

La aplicación fue construida como un generador sintético masivo orientado a ampliar el dataset `employees` de MySQL sin depender de mantener todos los registros en memoria. La solución combina una interfaz web en Flask con un motor de generación por streaming y exportadores por lotes.

## Objetivos de diseño

Durante la construcción se priorizaron estos principios:

- generación incremental con bajo consumo de memoria
- reproducibilidad mediante `seed`
- estructura modular por responsabilidad
- compatibilidad práctica con MySQL
- validación temprana de configuraciones inválidas
- facilidad de extensión para nuevas tablas o formatos

## Arquitectura general

La app sigue una arquitectura ligera por capas:

### 1. Capa web

Responsable de recibir configuración del usuario y mostrar estado.

- `app.py`
- `templates/base.html`
- `templates/index.html`
- `templates/job.html`
- `static/styles.css`

Funciones principales:

- renderizar el formulario de configuración
- iniciar un job en background
- exponer estado del job en JSON
- permitir descarga de archivos generados

### 2. Capa de configuración

Responsable de centralizar parámetros globales y contrato interno.

- `config.py`

Contiene:

- `AppSettings`: variables de entorno y defaults del sistema
- `GenerationConfig`: configuración tipada de una ejecución

### 3. Capa de validación

Responsable de traducir datos del formulario a configuración segura.

- `services/validator.py`

Valida:

- tablas seleccionadas
- cantidades por tabla
- límites máximos
- rangos de fechas
- distribución elegida
- dependencias relacionales entre tablas

### 4. Capa de generación

Responsable de producir filas sintéticas por tabla.

- `generators/employees.py`
- `generators/departments.py`
- `generators/relations.py`
- `generators/salaries.py`
- `generators/titles.py`

Cada módulo genera diccionarios fila por fila usando `yield`.

### 5. Capa de orquestación

Responsable de coordinar un job completo.

- `services/generation_service.py`
- `services/job_store.py`

Funciones principales:

- preparar dependencias previas
- decidir el orden de generación
- agrupar filas en batches
- enviar cada lote al writer correspondiente
- reportar progreso y métricas

### 6. Capa de salida

Responsable de persistir los datos generados.

- `services/db_writer.py`

Soporta:

- archivos SQL con bloques `INSERT INTO`
- archivos CSV
- archivos JSON Lines
- inserción directa en MySQL mediante `executemany`

## Flujo completo de ejecución

1. El usuario configura el formulario en `/`.
2. `app.py` recibe el `POST /generate`.
3. `services/validator.py` transforma y valida la entrada.
4. Se crea un job en memoria con `JobStore`.
5. Se lanza un `Thread` para no bloquear la UI.
6. `GenerationService` recorre las tablas en orden.
7. Cada generador produce filas secuencialmente.
8. Las filas se agrupan por `batch_size`.
9. El writer correspondiente persiste cada lote.
10. El job publica progreso, archivos y métricas.
11. La vista `/jobs/<id>` consulta `/api/jobs/<id>` hasta terminar.

## Decisiones de implementación

### Generación por streaming

Se eligió `yield` en lugar de construir listas completas porque el objetivo explícito del proyecto es soportar millones de registros. Esta decisión reduce presión de memoria y permite escribir a disco o a base de datos mientras las filas se van generando.

### Generación determinística

Se introdujo una lógica pseudoaleatoria estable en `utils/distributions.py` basada en `seed`, índice y saltos internos. Eso permite reproducibilidad sin tener que almacenar estado global complejo.

### Integridad relacional básica

La app garantiza:

- claves primarias únicas para empleados
- departamentos válidos
- referencias válidas desde tablas hijas
- cronologías crecientes dentro de historiales
- edades mínimas legales para contratación

No intenta replicar con exactitud absoluta toda la semántica histórica del dataset original, pero sí produce datos coherentes y utilizables para pruebas, carga e importación.

### Exportación desacoplada

Los generadores no conocen el formato final. Esa responsabilidad queda en `db_writer.py`. Esto permite agregar formatos nuevos sin tocar la lógica de negocio.

### Jobs en memoria

Para mantener la implementación simple y funcional en localhost se usó un almacén en memoria con `Thread`. Es suficiente para entorno local y prototipos. En una evolución futura podría reemplazarse por Celery, Redis o RQ.

## Diseño por módulo

### `generators/employees.py`

Construye:

- `emp_no` incremental
- `birth_date`
- `first_name`
- `last_name`
- `gender`
- `hire_date`

Se soporta `Faker` cuando está disponible. Si no, existe un fallback interno con catálogos de nombres realistas para que la app siga funcionando.

### `generators/departments.py`

Produce códigos `d001` a `d999` y nombres de departamento a partir de un catálogo base con extensión automática.

### `generators/relations.py`

Modela:

- `dept_emp`
- `dept_manager`

La lógica usa asignación secuencial de historiales por empleado y por departamento para evitar solapamientos temporales inválidos.

### `generators/salaries.py`

Genera múltiples salarios por empleado con una progresión ascendente y rangos afectados por la distribución elegida:

- uniforme
- normal
- personalizada por pesos

### `generators/titles.py`

Genera trayectorias de puesto mediante tracks predefinidos para simular evolución profesional.

## Validaciones implementadas

La validación se construyó en dos momentos:

### Validación de entrada

Antes de crear el job se revisa:

- que exista al menos una tabla seleccionada
- que las cantidades sean numéricas y no negativas
- que las tablas dependientes incluyan sus prerequisitos
- que los rangos de fechas sean válidos
- que `departments` no supere 999 registros
- que la distribución personalizada sea JSON válido

### Validación de relaciones

Antes de generar se verifica:

- que existan los departamentos necesarios
- que `employees` tenga volumen válido
- que `dept_emp` y `dept_manager` respeten límites mínimos de coherencia

## Estrategia de batching

El parámetro `batch_size` se usa para controlar el equilibrio entre memoria y velocidad.

- `streaming`: lotes más pequeños para liberar memoria más rápido
- `bulk_insert`: lotes más grandes para favorecer throughput

Esta lógica vive en `GenerationService`, no en los generadores.

## Compatibilidad con MySQL

La construcción de la capa de salida buscó ser operativa con flujos reales de importación:

- SQL con sentencias `INSERT INTO`
- CSV compatible con `LOAD DATA LOCAL INFILE`
- scripts auxiliares `load_*.dump` cuando el formato es CSV
- inserción directa a MySQL usando `PyMySQL`

## Logging, progreso y métricas

Se añadieron tres mecanismos:

- logging por job con `logging`
- progreso porcentual en `JobStore`
- métricas finales:
  - tiempo total
  - filas por segundo
  - segundos por millón
  - estrategia de memoria usada

## Testing

Se incluyeron pruebas automáticas en `tests/test_generator_integrity.py` para verificar:

- unicidad de claves de empleados
- consistencia de fechas
- referencias válidas a empleados y departamentos
- conteos esperados en tablas dependientes

También se dejó `pytest.ini` para encapsular la ejecución de pruebas sobre la carpeta `tests`.

## Limitaciones actuales

- los jobs se pierden al reiniciar la app
- no existe persistencia de estado ni cola externa
- no hay WebSockets, solo polling HTTP
- la escritura directa asume que el esquema ya existe
- la validación temporal es sólida pero simplificada frente al dataset original

## Posibles siguientes mejoras

- Celery + Redis para jobs distribuidos
- WebSockets para progreso en tiempo real
- API REST separada del frontend
- Docker Compose con MySQL incluido
- generación paralela por tabla o por shard
- perfiles avanzados de distribución por departamento o por país
- exportación de manifiestos de carga

## Cómo reconstruir o extender la app

Si otro desarrollador necesita continuar esta solución, el camino esperado es:

1. ajustar validaciones en `services/validator.py`
2. agregar o extender generadores en `generators/`
3. registrar columnas/formato en `services/db_writer.py`
4. incorporar la tabla al orden de ejecución en `services/generation_service.py`
5. exponer la nueva opción en `templates/index.html`
6. agregar pruebas en `tests/`

## Conclusión

La aplicación fue construida como una base sólida para generación masiva en localhost, con una arquitectura suficientemente simple para entenderse rápido, pero suficientemente modular para crecer hacia un generador profesional de datasets para testing, benchmarking y simulación.
