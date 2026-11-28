"""Actividad 2. Diagnóstico de calidad de las dos fuentes (no modifica los datos).

Salidas en evidencias/exploracion/: tablas CSV, figuras PNG y diagnostico.json con las cifras citadas en el informe.
"""
import json
import re
import zipfile
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from normalizar import CATASTRO_XLSX, ESI_CSV, ESI_ZIP, EVID, clave

OUT = EVID / "exploracion"
OUT.mkdir(parents=True, exist_ok=True)
D = {}

# ---------------- Catastro ----------------
cat = pd.read_excel(CATASTRO_XLSX, dtype=str)
D["catastro_filas"], D["catastro_columnas"] = cat.shape
D["catastro_provincias"] = int(cat["Provincia"].nunique())
D["catastro_cantones"] = int(cat["Cantón"].nunique())

falt = cat.replace(r"^\s*$", np.nan, regex=True).isna().sum()  # celdas en blanco cuentan como faltantes
D["catastro_celdas_en_blanco"] = int(cat.apply(lambda s: s.str.fullmatch(r"\s+")).sum().sum())
D["catastro_placeholders_contacto"] = {
    "telefono_0": int((cat["Teléfono Principal"].str.strip() == "0").sum()),
    "correo_NO_SN": int(cat["Correo Electrónico"].str.strip().str.upper().isin(["NO", "SN", "S/N", "O"]).sum())}
falt = falt[falt > 0].sort_values(ascending=False)
pd.DataFrame({"faltantes": falt, "porcentaje": (falt / len(cat) * 100).round(2)}).to_csv(
    OUT / "catastro_faltantes.csv", encoding="utf-8-sig")
D["catastro_faltantes"] = {k: int(v) for k, v in falt.items()}

D["catastro_duplicados_exactos"] = int(cat.duplicated().sum())
nreg = cat["Número de Registro"]
D["catastro_numreg_claves_repetidas"] = int(nreg[nreg.duplicated()].nunique())
D["catastro_numreg_filas_repetidas"] = int(nreg.duplicated(keep=False).sum())
cod3 = cat["Código de Establecimiento RUC"].str.strip().str.zfill(3)
D["catastro_ruc_cod_grupos_sin_rellenar"] = int((cat.groupby(["RUC", "Código de Establecimiento RUC"]).size() > 1).sum())
g = cat.assign(cod3=cod3).groupby(["RUC", "cod3"]).size()
D["catastro_ruc_cod_grupos_repetidos"] = int((g > 1).sum())
D["catastro_ruc_cod_filas_repetidas"] = int(g[g > 1].sum())
cod = cat["Código de Establecimiento RUC"].dropna()
D["catastro_codigo_no_3_digitos"] = int((cod.str.len() != 3).sum())

for col in ["Tipo de Parroquia", "Categoría", "Actividad / Modalidad", "Clasificación",
            "Estado Registro del Establecimiento"]:
    vc = cat[col].value_counts(dropna=False)
    D[f"catastro_valores_{col}"] = int(cat[col].nunique())
    vc.to_csv(OUT / f"catastro_valores_{re.sub(r'[^a-z]+', '_', clave(col).lower())}.csv", encoding="utf-8-sig")

D["catastro_espacios_sobrantes"] = {
    c: int((cat[c].dropna() != cat[c].dropna().str.strip().str.replace(r"\s+", " ", regex=True)).sum())
    for c in ["Nombre Comercial", "Parroquia", "Cantón", "Provincia"]}
D["catastro_referencias_html"] = int(cat["Referencia de Dirección"].str.contains(r"<[^>]+>", na=False).sum())
D["catastro_estado"] = cat["Estado Registro del Establecimiento"].value_counts().to_dict()
fechas = pd.to_datetime(cat["Fecha de Registro"], errors="coerce")
D["catastro_fecha_min"], D["catastro_fecha_max"] = str(fechas.min().date()), str(fechas.max().date())
D["catastro_fecha_no_convertible"] = int(fechas.isna().sum())
est_prov = cat["Provincia"].value_counts()

# ---------------- ESI 2024 (por trozos, directo desde el zip) ----------------
nulos, sin_esp, vc = Counter(), Counter(), {c: Counter() for c in
    ["tip_movi", "tip_naci", "anio_movi", "sex_migr", "via_tran", "mot_viam", "subcont_prod",
     "pro_jefm", "can_jefm", "jef_migr"]}
ids, filas, edad_min, edad_max, edad_cero = [], 0, 999, -1, 0
tur_prov, tur_cant = Counter(), Counter()
with zipfile.ZipFile(ESI_ZIP) as z:
    for ch in pd.read_csv(z.open(ESI_CSV), dtype=str, chunksize=500_000):
        filas += len(ch)
        nulos.update(ch.isna().sum().to_dict())
        sin_esp.update((ch == "Sin especificar").sum().to_dict())
        for c in vc:
            vc[c].update(ch[c].value_counts(dropna=False).to_dict())
        ids.append(ch["id_secuencial"].astype(np.int64).to_numpy())
        e = pd.to_numeric(ch["edad"], errors="coerce")
        edad_min, edad_max = min(edad_min, e.min()), max(edad_max, e.max())
        edad_cero += int((e == 0).sum())
        t = ch[(ch.tip_movi == "Entrada") & (ch.tip_naci == "Extranjero") & (ch.mot_viam == "Turismo")]
        tur_prov.update(t["pro_jefm"].value_counts().to_dict())
        tur_cant.update((t["pro_jefm"] + "|" + t["can_jefm"]).value_counts().to_dict())
        cols = list(ch.columns)

ids = np.concatenate(ids)
D["esi_filas"], D["esi_columnas"] = filas, len(cols)
D["esi_id_duplicados"] = int(len(ids) - len(np.unique(ids)))
D["esi_nulos"] = {k: int(v) for k, v in nulos.items() if v}
D["esi_sin_especificar"] = {k: int(v) for k, v in sin_esp.items() if v}
D["esi_valores"] = {c: {str(k): int(v) for k, v in cnt.most_common()} for c, cnt in vc.items()}
D["esi_edad"] = {"min": float(edad_min), "max": float(edad_max), "cero": edad_cero}
D["esi_turismo_extranjeros_entrada"] = int(sum(tur_prov.values()))
D["esi_turismo_por_provincia"] = dict(tur_prov.most_common())
D["esi_turismo_cantones"] = len(tur_cant)

# ---------------- Cruce de claves ----------------
k_cat = {clave(p): p for p in cat["Provincia"].dropna().unique()}
k_esi = {clave(p): p for p in vc["pro_jefm"]}
D["cruce_texto_exacto"] = len(set(cat["Provincia"].dropna()) & set(vc["pro_jefm"]))
D["cruce_emparejadas"] = len(k_cat.keys() & k_esi.keys())
D["cruce_solo_catastro"] = sorted(k_cat.keys() - k_esi.keys())
D["cruce_solo_esi"] = sorted(k_esi.keys() - k_cat.keys())
kc_cat = {(clave(p), clave(c)) for p, c in cat[["Provincia", "Cantón"]].dropna().drop_duplicates().itertuples(index=False)}
kc_esi = {(clave(s.split("|")[0]), clave(s.split("|")[1])) for s in tur_cant}
D["cruce_cantones_esi_sin_par"] = sorted("|".join(k) for k in kc_esi - kc_cat)

cruce = pd.DataFrame({"provincia_catastro": est_prov.index, "establecimientos": est_prov.values})
cruce["clave"] = cruce.provincia_catastro.map(clave)
cruce["nombre_esi"] = cruce.clave.map(k_esi).fillna("(sin jefatura)")
cruce["llegadas_turismo"] = cruce.nombre_esi.map(tur_prov).fillna(0).astype(int)
cruce.to_csv(OUT / "cruce_provincias_preliminar.csv", index=False, encoding="utf-8-sig")

(OUT / "diagnostico.json").write_text(json.dumps(D, ensure_ascii=False, indent=2, default=int), encoding="utf-8")

# ---------------- Figuras ----------------
plt.rcParams.update({"font.size": 9})
fig, ax = plt.subplots(figsize=(9, 4.5))
pct = falt / len(cat) * 100
ax.barh(pct.index[::-1], pct.values[::-1], color="#4a6fa5")
for i, (p, n) in enumerate(zip(pct.values[::-1], falt.values[::-1])):
    ax.text(p + 1, i, f"{p:.1f} % ({n:,})".replace(",", "."), va="center", fontsize=8, color="#555")
ax.set_xlim(0, 100); ax.set_xlabel("Porcentaje de valores faltantes")
ax.set_title("Catastro Turístico: atributos con valores faltantes")
fig.tight_layout(); fig.savefig(OUT / "fig_catastro_faltantes.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(9, 5.5))
ax.barh(est_prov.index[::-1], est_prov.values[::-1], color="#4a6fa5")
for i, n in enumerate(est_prov.values[::-1]):
    ax.text(n + 100, i, f"{n:,}".replace(",", "."), va="center", fontsize=7, color="#555")
ax.set_xlabel("Establecimientos registrados"); ax.set_title("Catastro Turístico: establecimientos por provincia")
fig.tight_layout(); fig.savefig(OUT / "fig_catastro_provincias.png", dpi=200); plt.close(fig)

print(json.dumps({k: D[k] for k in ["catastro_filas", "catastro_duplicados_exactos", "esi_filas",
      "esi_id_duplicados", "esi_turismo_extranjeros_entrada", "cruce_emparejadas", "cruce_texto_exacto"]}, indent=1))
