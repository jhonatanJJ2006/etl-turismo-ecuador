"""Validación del conjunto integrado. Termina con código 1 si alguna comprobación falla.

Cruza las salidas del ETL con los controles de 02_etl.py y con el diagnóstico independiente de 01_explorar.py.
Resultado en evidencias/validacion.txt.
"""
import json
import sqlite3
import sys

import pandas as pd

from normalizar import DPA_PROVINCIA, EVID, RESULT, clave

C = json.loads((EVID / "controles_etl.json").read_text(encoding="utf-8"))
D = json.loads((EVID / "exploracion" / "diagnostico.json").read_text(encoding="utf-8"))
leer = lambda n: pd.read_csv(RESULT / f"{n}.csv", dtype={"cod_dpa_provincia": str, "codigo_establecimiento": str, "ruc": str, "telefono": str})
cat, prov, cant = leer("catastro_limpio"), leer("turismo_provincia_2024"), leer("turismo_canton_2024")
mes, hecho = leer("llegadas_mes_provincia_2024"), leer("hecho_llegadas_turismo_2024")
LLEGADAS = C["esi_filtradas"]
res = []


def check(desc, ok):
    res.append(f"[{'OK ' if ok else 'FALLA'}] {desc}")


# Completitud de la integración
check(f"Las 24 provincias del catastro están en la salida provincial ({len(prov)})",
      len(prov) == 24 and prov.prov_clave.is_unique and set(prov.prov_clave) == set(DPA_PROVINCIA))
check("Todas las provincias tienen código DPA válido de 2 dígitos",
      prov.cod_dpa_provincia.str.fullmatch(r"\d{2}").all())
check(f"Ninguna provincia del ESI quedó sin par en el catastro ({C['esi_prov_sin_par']})", C["esi_prov_sin_par"] == [])
check(f"Ningún cantón de jefatura del ESI quedó sin par ({C['esi_canton_sin_par']})", C["esi_canton_sin_par"] == [])
check(f"Provincias con jefatura de migración = 14 ({int(prov.tiene_jefatura_migracion.sum())})",
      int(prov.tiene_jefatura_migracion.sum()) == 14)

# Conservación de totales
esperado = C["catastro_leidas"] - C["catastro_dup_exactos"] - C["catastro_dup_numero_registro"]
check(f"Establecimientos: {C['catastro_leidas']:,} leídos - {C['catastro_dup_exactos']} duplicados exactos - "
      f"{C['catastro_dup_numero_registro']} colisiones de registro = {esperado:,} = filas limpias = suma provincial = suma cantonal",
      esperado == len(cat) == prov.establecimientos.sum() == cant.establecimientos.sum())
check(f"Llegadas de extranjeros por turismo = {LLEGADAS:,} en hecho, provincia, cantón y mes",
      LLEGADAS == hecho.llegadas.sum() == prov.llegadas_turismo.sum() == cant.llegadas_turismo.sum() == mes.llegadas.sum())
check("Llegadas coinciden con el conteo independiente de 01_explorar.py (703.110)",
      LLEGADAS == D["esi_turismo_extranjeros_entrada"] == 703_110)
dif = {k: v for k, v in D["esi_turismo_por_provincia"].items()
       if prov.set_index("prov_clave").llegadas_turismo.get(clave(k)) != v}
check(f"Llegadas por provincia idénticas al diagnóstico independiente (diferencias: {dif})", dif == {})
vias = [c for c in prov.columns if c.startswith("llegadas_") and c not in ("llegadas_turismo", "llegadas_por_establecimiento")]
check(f"Suma por medio de transporte ({', '.join(vias)}) = llegadas_turismo en cada provincia",
      (prov[vias].sum(axis=1) == prov.llegadas_turismo).all())
grp = [c for c in prov.columns if c.startswith("est_")]
check("Suma por grupo de actividad = establecimientos en cada provincia",
      (prov[grp].sum(axis=1) == prov.establecimientos).all())
check("Provincias sin jefatura tienen 0 llegadas y las con jefatura > 0",
      (prov.loc[~prov.tiene_jefatura_migracion, "llegadas_turismo"] == 0).all()
      and (prov.loc[prov.tiene_jefatura_migracion, "llegadas_turismo"] > 0).all())

# Calidad del dato limpio
check("Número de Registro único en catastro_limpio", cat.numero_registro.is_unique)
check("Sin duplicados exactos en catastro_limpio", not cat.duplicated().any())
check("Claves de enlace sin nulos (prov_clave, canton_clave)", cat[["prov_clave", "canton_clave"]].notna().all().all())
check(f"Tipo de parroquia con valores homologados {sorted(cat.tipo_parroquia.unique())}",
      set(cat.tipo_parroquia) <= {"Urbana", "Rural", "No especificado"})
check("Código de establecimiento con 3 dígitos", cat.codigo_establecimiento.dropna().astype(str).str.len().eq(3).all())
check("Sin etiquetas HTML en referencias de dirección",
      not cat.referencia_direccion.str.contains(r"<[^>]+>", na=False).any())
check(f"Categoría reducida de {C['distintos_categoria_norm'][0]} a {C['distintos_categoria_norm'][1]} etiquetas",
      C["distintos_categoria_norm"][1] < C["distintos_categoria_norm"][0])
check("Meses del 1 al 12 y sin valores negativos", set(mes.mes) == set(range(1, 13)) and (hecho.llegadas > 0).all())
check("Sin espacios sobrantes en nombre comercial",
      not (cat.nombre_comercial.dropna() != cat.nombre_comercial.dropna().str.strip()).any())

# Carga
with sqlite3.connect(RESULT / "turismo_bi.sqlite") as con:
    tablas = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in C["filas_salida"]}
    sql_total = con.execute("SELECT SUM(llegadas_turismo), SUM(establecimientos) FROM turismo_provincia_2024").fetchone()
check(f"Tablas SQLite con el mismo número de filas que los CSV {tablas}", tablas == C["filas_salida"])
check(f"Consulta SQL de control sobre turismo_provincia_2024: {sql_total}", sql_total == (LLEGADAS, len(cat)))

texto = "\n".join(res)
ok = all(r.startswith("[OK") for r in res)
texto += f"\n\nResultado: {sum(r.startswith('[OK') for r in res)}/{len(res)} comprobaciones superadas\n"
(EVID / "validacion.txt").write_text(texto, encoding="utf-8")
print(texto)
sys.exit(0 if ok else 1)
