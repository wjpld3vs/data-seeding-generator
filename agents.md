# Agents Guide

## Propósito del proyecto

Este repositorio contiene una aplicación web en Flask para generar datos sintéticos masivos compatibles con el esquema clásico de MySQL Employees Sample Database.

La app está diseñada para:

- ampliar el volumen de datos de `employees`
- producir exportaciones listas para MySQL
- trabajar por streaming y por lotes
- conservar integridad referencial básica entre tablas

## Stack principal

- Python 3.13
- Flask + Jinja2
- PyMySQL opcional para escritura directa
- Faker opcional, con fallback local para nombres
- Pytest para pruebas

## Estructura clave

- `app.py`: punto de entrada Flask, rutas web y endpoints de estado/descarga
- `config.py`: configuración por entorno y dataclasses de generación
- `generators/`: generadores por tabla
- `services/generation_service.py`: orquestación de jobs, batching y métricas
- `services/db_writer.py`: exportación a SQL, CSV, JSONL o MySQL
- `services/validator.py`: validación de formularios y reglas relacionales
- `services/job_store.py`: estado de jobs en memoria
- `templates/`: interfaz web
- `tests/`: pruebas automáticas

## Reglas de trabajo recomendadas

- Mantener generación por `yield` y evitar cargar datasets completos en memoria.
- Preservar el orden de carga relacional: `departments`, `employees`, `dept_emp`, `dept_manager`, `salaries`, `titles`.
- No romper la compatibilidad de exportación con MySQL.
- Si se agregan tablas nuevas, extender:
  - validaciones en `services/validator.py`
  - columnas/exportación en `services/db_writer.py`
  - orden de ejecución en `services/generation_service.py`
  - UI en `templates/index.html`
- Mantener pruebas mínimas de integridad cuando cambie la lógica generativa.

## Convenciones importantes

- `JSON` se exporta como `JSON Lines` para permitir streaming masivo.
- `dept_no` sigue el formato `d001` a `d999`.
- `emp_no` arranca por defecto en `5000001` para facilitar extensión sobre una base preexistente.
- Los jobs corren en background con `Thread` y el estado se guarda en memoria.

## Limitaciones actuales

- El estado de jobs no persiste tras reiniciar la app.
- No hay cola distribuida ni Celery todavía.
- La escritura directa a MySQL depende de tener `PyMySQL` instalado y la base disponible.
- La integridad referencial es consistente a nivel de claves y cronología básica, pero no modela todas las sutilezas históricas posibles del dataset original.

## Flujo sugerido para cambios

1. Ajustar la validación si cambia el contrato de entrada.
2. Modificar o agregar generadores.
3. Adaptar exportadores si cambia el esquema.
4. Verificar desde la UI y con `pytest`.
5. Documentar el cambio en `README.md` o en la documentación técnica si afecta arquitectura.
