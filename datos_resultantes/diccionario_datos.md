# Diccionario de datos de las salidas del ETL

Todos los archivos están en CSV UTF-8 (con BOM, para que Excel los abra bien) y como tablas homónimas en `turismo_bi.sqlite`.
**Geografía del ESI = provincia y cantón del puesto de control migratorio, no el destino del viaje.**
Las claves `prov_clave` y `canton_clave` son el nombre en mayúsculas, sin tildes y sin espacios sobrantes.

## turismo_provincia_2024 (conjunto integrado principal, 24 filas)

| Columna | Tipo | Origen | Descripción |
|---|---|---|---|
| anio | entero | fijo | Año de referencia (2024) |
| prov_clave | texto | ambas | Clave de enlace normalizada |
| cod_dpa_provincia | texto(2) | catálogo DPA INEC | Código oficial de provincia (01–24) |
| provincia | texto | catastro | Nombre de la provincia con tildes |
| establecimientos | entero | catastro | Establecimientos turísticos registrados (después de la limpieza) |
| ratificados | entero | catastro | Establecimientos en estado RATIFICADO |
| cantones_con_oferta | entero | catastro | Cantones con al menos un establecimiento |
| est_* | entero | catastro | Establecimientos por grupo de actividad homologado (7 grupos) |
| llegadas_turismo | entero | ESI | Entradas de extranjeros con motivo turismo registradas en jefaturas de la provincia |
| jefaturas | entero | ESI | Puestos de control con llegadas turísticas |
| llegadas_aerea / terrestre / maritima / fluvial | entero | ESI | Llegadas por medio de transporte |
| tiene_jefatura_migracion | booleano | integración | Verdadero si la provincia tiene par en el ESI |
| pct_oferta_nacional | decimal | derivado | % de los establecimientos del país |
| pct_llegadas_nacional | decimal | derivado | % de las llegadas turísticas del país |
| llegadas_por_establecimiento | decimal | derivado | llegadas_turismo / establecimientos |

## turismo_canton_2024 (212 filas)
Igual que la anterior, pero a nivel de cantón (`canton_clave`, `canton`), con `establecimientos`, `llegadas_turismo`,
`jefaturas` y `tiene_jefatura_migracion`. Son 212 combinaciones provincia–cantón: hay nombres de cantón repetidos en
distintas provincias, como BOLÍVAR en Carchi y en Manabí.

## llegadas_mes_provincia_2024 (147 filas)
`anio`, `mes` (1–12), `cod_dpa_provincia`, `provincia`, `prov_clave`, `llegadas`.

## hecho_llegadas_turismo_2024 (718 filas)
Hecho agregado al grano `prov_clave` × `canton_clave` × `jefatura` × `mes` × `via` × `cont_res` (continente de residencia),
con la métrica `llegadas`. Aquí `cont_res = "No especificado"` reemplaza el valor original "Sin especificar".

## dim_provincia (24 filas)
`cod_dpa_provincia`, `prov_clave`, `provincia`, `tiene_jefatura_migracion`.

## catastro_limpio (30.041 filas)
Catastro después de la limpieza; una fila por `numero_registro`. Conserva las 20 columnas originales con nombres en
snake_case y añade:
- `actividad_grupo`, `clasificacion_norm` y `categoria_norm`: categorías homologadas. Las columnas `*_original` conservan el valor fuente.
- `ruc_codigo_repetido`: verdadero si otro registro comparte RUC y código de establecimiento.
- `prov_clave`, `canton_clave` y `cod_dpa_provincia`.
