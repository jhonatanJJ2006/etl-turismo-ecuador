"""Actividad 3. Proceso ETL: extracción, transformación, integración y carga.

Entrada : datos_fuente/ (archivos originales, no se modifican)
Salida  : datos_resultantes/*.csv, datos_resultantes/turismo_bi.sqlite
Evidencia: evidencias/log_etl.txt y evidencias/controles_etl.json (los usa 03_validar.py)
"""
import html
import json
import sqlite3
import zipfile
from datetime import datetime

import numpy as np
import pandas as pd

from normalizar import (ACTIVIDAD_GRUPO, CATASTRO_XLSX, CLASIFICACION_EQUIV, DPA_PROVINCIA, ESI_CSV,
                        ESI_ZIP, EVID, MESES, RESULT, categoria_norm, clave)

RESULT.mkdir(exist_ok=True)
EVID.mkdir(exist_ok=True)
LOG, C = [], {}


def log(msg):
    linea = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(linea)
    LOG.append(linea)


# =====================================================================
# 1. EXTRACCIÓN
# =====================================================================
log("EXTRACCIÓN")
cat = pd.read_excel(CATASTRO_XLSX, dtype=str)
C["catastro_leidas"] = len(cat)
log(f"  Catastro: {len(cat):,} filas x {cat.shape[1]} columnas desde {CATASTRO_XLSX.name}")

ESI_COLS = ["id_secuencial", "tip_movi", "tip_naci", "mot_viam", "mes_movi", "via_tran",
            "cont_res", "jef_migr", "pro_jefm", "can_jefm"]
partes, esi_leidas = [], 0
with zipfile.ZipFile(ESI_ZIP) as z:
    for ch in pd.read_csv(z.open(ESI_CSV), usecols=ESI_COLS, dtype=str, chunksize=500_000):
        esi_leidas += len(ch)
        # Filtro de la necesidad de información: llegadas de extranjeros por turismo
        partes.append(ch[(ch.tip_movi == "Entrada") & (ch.tip_naci == "Extranjero") & (ch.mot_viam == "Turismo")])
esi = pd.concat(partes, ignore_index=True)
C["esi_leidas"], C["esi_filtradas"] = esi_leidas, len(esi)
log(f"  ESI 2024: {esi_leidas:,} movimientos leídos por trozos desde {ESI_ZIP.name}")
log(f"  ESI 2024: {len(esi):,} tras filtrar Entrada + Extranjero + Turismo")

# =====================================================================
# 2. TRANSFORMACIÓN - Catastro Turístico
# =====================================================================
log("TRANSFORMACIÓN catastro")
C["catastro_dup_exactos"] = int(cat.duplicated().sum())
cat = cat.drop_duplicates()
log(f"  T1 duplicados exactos eliminados: {C['catastro_dup_exactos']} -> {len(cat):,} filas")

for col in cat.columns:  # T2 recorte de espacios y espacios internos múltiples; celdas vacías a nulo
    cat[col] = cat[col].str.strip().str.replace(r"\s+", " ", regex=True).replace("", np.nan)
log("  T2 espacios recortados y celdas en blanco convertidas a nulo en las 20 columnas")

tel_ph = cat["Teléfono Principal"].isin(["0"])
mail_ph = cat["Correo Electrónico"].str.upper().isin(["NO", "SN", "S/N", "O"])
cat.loc[tel_ph, "Teléfono Principal"] = np.nan
cat.loc[mail_ph, "Correo Electrónico"] = np.nan
C["catastro_placeholders_a_nulo"] = int(tel_ph.sum() + mail_ph.sum())
log(f"  T3 valores de relleno ('0', 'NO', 'SN') en contacto -> nulo: {C['catastro_placeholders_a_nulo']}")

cat["Fecha de Registro"] = pd.to_datetime(cat["Fecha de Registro"], errors="raise").dt.date
cat["_ratif"] = cat["Estado Registro del Establecimiento"].eq("RATIFICADO")
antes = len(cat)
cat = (cat.sort_values(["Número de Registro", "_ratif", "Fecha de Registro"], ascending=[True, False, False])
          .drop_duplicates("Número de Registro", keep="first").drop(columns="_ratif"))
C["catastro_dup_numero_registro"] = antes - len(cat)
log(f"  T4 grano = Número de Registro; colisiones resueltas (ratificado y más reciente): "
    f"{C['catastro_dup_numero_registro']} -> {len(cat):,} filas")

cat["Código de Establecimiento RUC"] = cat["Código de Establecimiento RUC"].str.zfill(3)
rep = cat.duplicated(["RUC", "Código de Establecimiento RUC"], keep=False) & cat["Código de Establecimiento RUC"].notna()
cat["ruc_codigo_repetido"] = rep
C["catastro_ruc_codigo_repetido_filas"] = int(rep.sum())
log(f"  T5 código de establecimiento a 3 dígitos; {int(rep.sum())} filas con RUC+código repetido "
    "se conservan y se marcan (son registros distintos del mismo local)")

cat["Tipo de Parroquia"] = cat["Tipo de Parroquia"].str.capitalize().fillna("No especificado")
log(f"  T6 tipo de parroquia homologado: {sorted(cat['Tipo de Parroquia'].unique())}")

html_mask = cat["Referencia de Dirección"].str.contains(r"<[^>]+>", na=False)
cat["Referencia de Dirección"] = (cat["Referencia de Dirección"].str.replace(r"<[^>]+>", " ", regex=True)
                                  .map(lambda x: html.unescape(x) if isinstance(x, str) else x)
                                  .str.replace(r"\s+", " ", regex=True).str.strip().replace("", np.nan))
C["catastro_html_limpiado"] = int(html_mask.sum())
log(f"  T7 etiquetas HTML eliminadas en {int(html_mask.sum())} referencias de dirección")

cat["actividad_grupo"] = cat["Actividad / Modalidad"].map(ACTIVIDAD_GRUPO)
cat["clasificacion_norm"] = cat["Clasificación"].replace(CLASIFICACION_EQUIV)
cat["categoria_norm"] = cat["Categoría"].map(categoria_norm)
assert cat["actividad_grupo"].notna().all(), "actividad sin equivalencia en ACTIVIDAD_GRUPO"
for a, b in [("Actividad / Modalidad", "actividad_grupo"), ("Clasificación", "clasificacion_norm"),
             ("Categoría", "categoria_norm")]:
    C[f"distintos_{b}"] = [int(cat[a].nunique()), int(cat[b].nunique())]
    log(f"  T8 {a}: {cat[a].nunique()} etiquetas -> {cat[b].nunique()} tras homologar")

cat["prov_clave"] = cat["Provincia"].map(clave)
cat["canton_clave"] = cat["Cantón"].map(clave)
cat["cod_dpa_provincia"] = cat["prov_clave"].map(DPA_PROVINCIA)
assert cat["cod_dpa_provincia"].notna().all(), "provincia sin código DPA"
log("  T9 claves prov_clave / canton_clave generadas y código DPA asignado a las 24 provincias")

cat = cat.rename(columns={
    "RUC": "ruc", "Código de Establecimiento RUC": "codigo_establecimiento", "Nombre Comercial": "nombre_comercial",
    "Número de Registro": "numero_registro", "Fecha de Registro": "fecha_registro",
    "Actividad / Modalidad": "actividad_original", "Clasificación": "clasificacion_original",
    "Categoría": "categoria_original", "Razón social (Propietario)": "razon_social",
    "Representante Legal": "representante_legal", "Provincia": "provincia", "Cantón": "canton",
    "Parroquia": "parroquia", "Tipo de Parroquia": "tipo_parroquia", "Dirección": "direccion",
    "Referencia de Dirección": "referencia_direccion", "Teléfono Principal": "telefono",
    "Correo Electrónico": "correo", "Dirección Web": "web", "Estado Registro del Establecimiento": "estado_registro",
}).sort_values(["cod_dpa_provincia", "canton_clave", "numero_registro"])
C["catastro_final"] = len(cat)

# =====================================================================
# 2. TRANSFORMACIÓN - ESI 2024
# =====================================================================
log("TRANSFORMACIÓN ESI")
esi = esi.replace("Sin especificar", np.nan)
C["esi_sin_especificar_cont_res"] = int(esi["cont_res"].isna().sum())
esi["cont_res"] = esi["cont_res"].fillna("No especificado")
log(f"  T10 'Sin especificar' tratado como ausente (continente de residencia: {C['esi_sin_especificar_cont_res']})")
VIA = {"Vía Aérea": "Aérea", "Vía terrestre": "Terrestre", "Vía Marítimo": "Marítima", "Vía fluvial": "Fluvial"}
assert set(esi.via_tran.unique()) <= VIA.keys(), esi.via_tran.unique()
esi["via"] = esi["via_tran"].map(VIA)
esi["mes"] = esi["mes_movi"].map(MESES)
assert esi["mes"].notna().all()
log("  T11 medio de transporte estandarizado (corrige 'Vía Marítimo') y mes en texto -> número")
esi["prov_clave"] = esi["pro_jefm"].map(clave)
esi["canton_clave"] = esi["can_jefm"].map(clave)
C["esi_id_duplicados_filtrado"] = int(esi["id_secuencial"].duplicated().sum())
log("  T12 claves de provincia y cantón de la jefatura normalizadas con la misma función que el catastro")

hecho = (esi.groupby(["prov_clave", "canton_clave", "jef_migr", "mes", "via", "cont_res"], as_index=False)
            .size().rename(columns={"size": "llegadas", "jef_migr": "jefatura"}))
hecho.insert(0, "anio", 2024)
log(f"  T13 agregación: {len(esi):,} movimientos -> {len(hecho):,} filas de hecho agregado")

# =====================================================================
# 3. INTEGRACIÓN (LEFT JOIN desde el catastro)
# =====================================================================
log("INTEGRACIÓN")
oferta_p = cat.groupby("prov_clave").agg(
    cod_dpa_provincia=("cod_dpa_provincia", "first"), provincia=("provincia", "first"),
    establecimientos=("numero_registro", "size"),
    ratificados=("estado_registro", lambda s: int((s == "RATIFICADO").sum())),
    cantones_con_oferta=("canton_clave", "nunique")).reset_index()
grupos = pd.crosstab(cat["prov_clave"], cat["actividad_grupo"])
grupos.columns = ["est_" + clave(c).lower().replace(" ", "_") for c in grupos.columns]
oferta_p = oferta_p.merge(grupos, left_on="prov_clave", right_index=True)

lleg_p = hecho.groupby("prov_clave").agg(llegadas_turismo=("llegadas", "sum"),
                                         jefaturas=("jefatura", "nunique")).reset_index()
via_p = hecho.pivot_table(index="prov_clave", columns="via", values="llegadas", aggfunc="sum", fill_value=0)
via_p.columns = ["llegadas_" + clave(c).lower() for c in via_p.columns]
lleg_p = lleg_p.merge(via_p, left_on="prov_clave", right_index=True)

C["esi_prov_sin_par"] = sorted(set(lleg_p.prov_clave) - set(oferta_p.prov_clave))
prov = oferta_p.merge(lleg_p, on="prov_clave", how="left", indicator=True)
prov["tiene_jefatura_migracion"] = prov.pop("_merge").eq("both")
num = [c for c in prov.columns if c.startswith("llegadas") or c == "jefaturas"]
prov[num] = prov[num].fillna(0).astype(int)
prov["pct_oferta_nacional"] = (prov.establecimientos / prov.establecimientos.sum() * 100).round(2)
prov["pct_llegadas_nacional"] = (prov.llegadas_turismo / prov.llegadas_turismo.sum() * 100).round(2)
prov["llegadas_por_establecimiento"] = (prov.llegadas_turismo / prov.establecimientos).round(2)
prov.insert(0, "anio", 2024)
prov = prov.sort_values("cod_dpa_provincia").reset_index(drop=True)
log(f"  Provincial: LEFT JOIN {len(oferta_p)} provincias catastro x {len(lleg_p)} provincias ESI -> "
    f"{len(prov)} filas; {int(prov.tiene_jefatura_migracion.sum())} con jefatura; ESI sin par: {C['esi_prov_sin_par']}")

oferta_c = cat.groupby(["prov_clave", "canton_clave"]).agg(
    cod_dpa_provincia=("cod_dpa_provincia", "first"), provincia=("provincia", "first"),
    canton=("canton", "first"), establecimientos=("numero_registro", "size")).reset_index()
lleg_c = hecho.groupby(["prov_clave", "canton_clave"]).agg(
    llegadas_turismo=("llegadas", "sum"), jefaturas=("jefatura", "nunique")).reset_index()
C["esi_canton_sin_par"] = sorted("|".join(k) for k in
    set(map(tuple, lleg_c[["prov_clave", "canton_clave"]].values)) -
    set(map(tuple, oferta_c[["prov_clave", "canton_clave"]].values)))
cant = oferta_c.merge(lleg_c, on=["prov_clave", "canton_clave"], how="left", indicator=True)
cant["tiene_jefatura_migracion"] = cant.pop("_merge").eq("both")
cant[["llegadas_turismo", "jefaturas"]] = cant[["llegadas_turismo", "jefaturas"]].fillna(0).astype(int)
cant.insert(0, "anio", 2024)
cant = cant.sort_values(["cod_dpa_provincia", "canton_clave"]).reset_index(drop=True)
log(f"  Cantonal: LEFT JOIN {len(oferta_c)} cantones catastro x {len(lleg_c)} cantones ESI -> "
    f"{len(cant)} filas; ESI sin par: {C['esi_canton_sin_par']}")

mes_p = (hecho.groupby(["prov_clave", "mes"], as_index=False)["llegadas"].sum()
         .merge(prov[["prov_clave", "cod_dpa_provincia", "provincia"]], on="prov_clave", how="left"))
mes_p.insert(0, "anio", 2024)
mes_p = mes_p[["anio", "mes", "cod_dpa_provincia", "provincia", "prov_clave", "llegadas"]]

dim_prov = prov[["cod_dpa_provincia", "prov_clave", "provincia", "tiene_jefatura_migracion"]]

# =====================================================================
# 4. CARGA
# =====================================================================
log("CARGA")
salidas = {"catastro_limpio": cat, "hecho_llegadas_turismo_2024": hecho, "dim_provincia": dim_prov,
           "turismo_provincia_2024": prov, "turismo_canton_2024": cant, "llegadas_mes_provincia_2024": mes_p}
db = RESULT / "turismo_bi.sqlite"
db.unlink(missing_ok=True)
with sqlite3.connect(db) as con:
    for nombre, df in salidas.items():
        df.to_csv(RESULT / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        df.to_sql(nombre, con, index=False)
        log(f"  {nombre}: {len(df):,} filas -> CSV y tabla SQLite")
C["filas_salida"] = {k: len(v) for k, v in salidas.items()}

(EVID / "controles_etl.json").write_text(json.dumps(C, ensure_ascii=False, indent=2), encoding="utf-8")
(EVID / "log_etl.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
log("ETL finalizado")
