# Data Seeding Generator

Aplicación web en Flask para generar datos sintéticos masivos compatibles con el esquema de MySQL Employees Sample Database (`employees`, `departments`, `dept_emp`, `dept_manager`, `salaries`, `titles`).

## Qué incluye

- Interfaz web en Flask + Jinja2 para configurar tablas, volumen, rangos de fechas, seed, batch size, modo y formato de salida.
- Generadores modulares por tabla con `yield` y escritura por lotes.
- Integridad referencial básica entre empleados, departamentos y tablas dependientes.
- Exportación a SQL, CSV y JSON Lines.
- Escritura directa a MySQL mediante `PyMySQL`.
- Validación de entrada, logging, progreso por trabajo y métricas de rendimiento.
- Pruebas automáticas para unicidad y coherencia relacional.

## Estructura

```text
project/
├── app.py
├── config.py
├── generators/
├── services/
├── static/
├── templates/
├── tests/
└── utils/
```

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Variables de entorno

Configura `.env` a partir de `.env.example`:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=secret
DB_NAME=employees
BATCH_SIZE=10000
MAX_RECORDS=10000000
START_EMP_NO=5000001
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
```

## Ejecución local

```bash
python app.py
```

Luego abre `http://127.0.0.1:5000`.

## Flujo de uso

1. Selecciona las tablas a generar.
2. Define el número de registros exactos por tabla.
3. Ajusta fechas, distribución, seed y batch size.
4. Elige si quieres exportar archivos o escribir directamente en MySQL.
5. Inicia el trabajo y consulta el progreso en tiempo real desde la pantalla del job.

## Importación en MySQL

### SQL

```bash
mysql -u root -p employees < generated/<job_id>/employees.sql
mysql -u root -p employees < generated/<job_id>/salaries.sql
```

### CSV

Cada trabajo genera archivos `load_<tabla>.dump` compatibles con `LOAD DATA LOCAL INFILE`.

```bash
mysql --local-infile=1 -u root -p employees < generated/<job_id>/load_employees.dump
```

## Ejemplo de generación masiva

- `employees`: 10,000,000
- `salaries`: 50,000,000
- `titles`: 20,000,000
- `mode`: `bulk_insert`
- `export_format`: `sql`
- `batch_size`: `50000`

Para ese volumen conviene:

- usar salida a archivos en SSD local
- elevar `MAX_RECORDS` en `.env`
- desactivar `Faker` si el throughput prima sobre la variedad de nombres
- importar tablas en orden: `departments`, `employees`, `dept_emp`, `dept_manager`, `salaries`, `titles`

## Tests

```bash
pytest
```

## Notas de escalabilidad

- Los generadores producen filas por streaming y no cargan datasets completos en memoria.
- El tamaño del batch controla el tradeoff entre memoria y velocidad.
- `JSON` se exporta como `JSON Lines` para soportar pipelines masivos.
- `PyMySQL` es opcional; si no está instalado, la escritura directa a MySQL devolverá un error explícito.
