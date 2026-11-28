# Integración y preparación de datos abiertos de turismo en Ecuador (2024)

Proyecto bimestral 1 de **Inteligencia de Negocios**, Universidad Técnica Particular de Loja (UTPL).
Autores: **Oscar Burneo** y **Jhonatan Jara**. Docente: Ángel Eduardo Encalada Encalada.

**Pregunta:** ¿cómo se distribuye en 2024 la oferta de establecimientos turísticos registrados en el Catastro del
Ministerio de Turismo frente a las llegadas de extranjeros por motivo de turismo, según la provincia del puesto de control
migratorio?

## Estructura

| Carpeta | Contenido |
|---|---|
| `datos_fuente/` | Archivos originales sin modificar: Catastro Turístico (XLSX), ESI 2024 (ZIP con CSV, vía Git LFS) y diccionarios ODS del INEC |
| `scripts_etl/` | Scripts Python del proceso (ver abajo) |
| `datos_resultantes/` | Conjunto integrado y tablas intermedias en CSV (UTF-8) y en la base `turismo_bi.sqlite` |
| `evidencias/` | Log de ejecución, controles, resultado de la validación, diagnóstico de calidad y figuras |

## Fuentes

| Fuente | Institución | Enlace | Licencia |
|---|---|---|---|
| Catastro Turístico (1.ª quincena feb. 2025, catastro nacional) | Ministerio de Turismo | https://www.datosabiertos.gob.ec/dataset/catastro-turistico-total | CC BY |
| Registro Estadístico de Entradas y Salidas Internacionales 2024 | INEC | https://www.datosabiertos.gob.ec/dataset/registros-estadistico-de-entradas-y-salidas-internacionales-2024 | CC BY |

Ambos archivos se descargaron del portal Datos Abiertos Ecuador el 27 de noviembre de 2026.

## Cómo ejecutar

Requisitos: Python 3.11+ y `pip install -r requirements.txt`. Para obtener el ZIP del ESI completo después de clonar se necesita
[Git LFS](https://git-lfs.com) (`git lfs pull`).

```bash
cd scripts_etl
python normalizar.py     # autocomprobaciones de las funciones de limpieza
python 01_explorar.py    # diagnóstico de calidad  -> evidencias/exploracion/
python 02_etl.py         # extracción, transformación, integración y carga -> datos_resultantes/
python 03_validar.py     # 23 comprobaciones; sale con código 1 si alguna falla -> evidencias/validacion.txt
python 04_figuras.py     # figuras del informe -> evidencias/figuras/
```

El proceso completo tarda unos 2 minutos. El CSV del ESI (2 GB) se lee por trozos directamente desde el ZIP y no se descomprime en disco.

## Resultado principal

`datos_resultantes/turismo_provincia_2024.csv`: una fila por provincia (24), con la oferta del catastro y las llegadas de
extranjeros por turismo según el puesto de control. Las columnas se describen en
[`datos_resultantes/diccionario_datos.md`](datos_resultantes/diccionario_datos.md).

> **Limitación:** la provincia del ESI es la de la jefatura de control migratorio (puerta de entrada), no el destino del viaje.
> Las 10 provincias sin jefatura tienen 0 llegadas atribuibles y no 0 turistas.
