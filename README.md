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

======
---

# 🧠 PROMPT PROFESIONAL

## Contexto del problema

Desarrolla una aplicación web en Flask (Python, ejecutándose en localhost) para generar datos sintéticos masivos (desde miles hasta millones de registros) con el objetivo de poblar y extender la base de datos del proyecto:

* test_db (MySQL Employees Sample Database)

Esta base contiene aproximadamente **4 millones de registros distribuidos en múltiples tablas (employees, salaries, titles, dept_emp, etc.)** ([pamelanf.github.io][1]).

La aplicación debe permitir generar datos consistentes con el esquema original para ampliar el volumen de datos (escenarios de big data, testing, benchmarking, etc.).

---

## Objetivo

Construir una aplicación web completa que:

1. Genere datos aleatorios realistas.
2. Sea altamente configurable.
3. Permita generar millones de registros eficientemente.
4. Mantenga integridad referencial entre tablas.
5. Exporte los datos en formatos compatibles con MySQL (INSERT, CSV, dumps).

---

## Requisitos funcionales

### 1. Interfaz Web (Frontend)

* Framework: Flask + Jinja2
* UI simple con Bootstrap o similar
* Formulario configurable con:

Campos obligatorios:

* Número de registros por tabla
* Tablas a generar:

  * employees
  * departments
  * dept_emp
  * dept_manager
  * salaries
  * titles
* Rango de fechas:

  * hire_date
  * birth_date
* Distribuciones:

  * uniforme
  * normal
  * personalizada
* Generación de:

  * nombres realistas
  * salarios coherentes
  * relaciones válidas

Opciones avanzadas:

* Seed para reproducibilidad
* Batch size (control de memoria)
* Modo:

  * streaming
  * bulk insert
* Export format:

  * SQL
  * CSV
  * JSON

---

### 2. Backend (Flask)

Estructura recomendada:

```
project/
│── app.py
│── config.py
│── generators/
│     ├── employees.py
│     ├── salaries.py
│     ├── departments.py
│── services/
│     ├── db_writer.py
│     ├── validator.py
│── templates/
│── static/
│── utils/
```

---

### 3. Generación de datos

Debe incluir:

#### a) Generadores modulares

* Generador de empleados:

  * emp_no incremental
  * nombres realistas (faker)
  * género
  * fechas válidas

* Generador de salarios:

  * múltiples registros por empleado
  * rangos coherentes

* Generador de títulos:

  * historial temporal consistente

* Generador de relaciones:

  * dept_emp
  * dept_manager

#### b) Integridad referencial

* FK consistentes
* fechas sin solapamientos inválidos
* jerarquía lógica:

  * empleado → departamento → salario → título

---

### 4. Rendimiento (CRÍTICO)

Soportar generación de millones de registros:

* Uso de generators (`yield`)
* Escritura por chunks
* Evitar cargar todo en memoria
* Soporte multiprocessing (opcional)
* Opcional:

  * integración con Celery / Redis

---

### 5. Exportación de datos

Opciones:

* Archivo `.sql`:

  * INSERT INTO masivos
* CSV:

  * compatible con `LOAD DATA INFILE`
* Dump estilo MySQL compatible con:

  * employees.sql
  * load_*.dump

---

### 6. Integración con MySQL

* Conexión usando:

  * mysqlclient o PyMySQL
* Modo:

  * escritura directa en DB
  * export para import manual

Compatibilidad con comandos tipo:

```bash
mysql -u root -p < employees.sql
```

([Chegg][2])

---

### 7. Validación

Implementar:

* Verificación de:

  * claves primarias únicas
  * relaciones válidas
  * coherencia temporal

* Tests automáticos:

  * conteo esperado
  * consistencia referencial

---

### 8. Configuración

Archivo `.env` o `config.py`:

```
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=secret
DB_NAME=employees
BATCH_SIZE=10000
MAX_RECORDS=10000000
```

---

### 9. Logging y monitoreo

* Logging estructurado
* Progreso de generación:

  * porcentaje
  * registros generados
* Métricas:

  * tiempo por millón de registros
  * uso de memoria

---

### 10. Seguridad básica

* Validación de inputs
* Límites de generación
* Protección contra inputs inválidos

---

## Requisitos no funcionales

* Código modular y extensible
* Buen manejo de memoria
* Documentación clara
* Preparado para escalar

---

## Ejemplo de funcionalidades esperadas

* Generar:

  * 10 millones de empleados
  * 50 millones de salarios
* Exportar en:

  * SQL listo para importar
* Mantener consistencia total

---

## Ejemplo de salida esperada

```sql
INSERT INTO employees VALUES
(1000001, '1980-05-12', 'John', 'Doe', 'M', '2010-03-01'),
...
```

---

## Extras opcionales (avanzado)

* API REST:

  * `/generate`
  * `/status`
* WebSockets para progreso en tiempo real
* Dockerización
* Integración con Airflow (pipelines de datos)
* Generación distribuida

---

## Tecnologías sugeridas

* Flask
* Faker
* Pandas (opcional)
* SQLAlchemy (opcional)
* multiprocessing / threading

---

## Entregables esperados

1. Código completo
2. Estructura del proyecto
3. Ejemplo de uso
4. Script de ejecución
5. Ejemplo de generación masiva
6. Instrucciones para importar en MySQL

---

## Instrucción final al modelo

Genera la aplicación completa siguiendo todos los requisitos anteriores, incluyendo:

* Código funcional
* Organización modular
* Buenas prácticas
* Ejemplo de ejecución local

---

# ✅ Resultado

Este prompt está diseñado para producir:

* Una app realista tipo **data generator profesional**
* Compatible con **datasets masivos estilo MySQL employees**
* Escalable a millones de registros
* Útil para **testing, benchmarking y simulación**

---