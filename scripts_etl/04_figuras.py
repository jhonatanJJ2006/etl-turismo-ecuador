"""Figuras para el informe: flujo ETL implementado (con conteos reales) y esquema estrella propuesto."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from normalizar import EVID

C = json.loads((EVID / "controles_etl.json").read_text(encoding="utf-8"))
OUT = EVID / "figuras"
OUT.mkdir(exist_ok=True)
fmt = lambda n: f"{n:,}".replace(",", ".")
AZUL, ARENA, VERDE, GRIS, TXT = "#e8eef6", "#f7efe2", "#e7f2ea", "#f4f5f7", "#1f3a5f"


def caja(ax, x, y, w, h, texto, color, borde=TXT, size=8.5, bold_first=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.015",
                                fc=color, ec=borde, lw=1.6))
    lineas = texto.split("\n")
    ax.text(x + w / 2, y + h / 2, "\n".join(lineas), ha="center", va="center", fontsize=size, color="#111",
            linespacing=1.45)


def flecha(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=TXT, lw=1.6))


# ---------- Flujo ETL implementado ----------
fig, ax = plt.subplots(figsize=(12, 6.2))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.text(0.5, 0.96, "Flujo ETL implementado: turismo en Ecuador 2024", ha="center", fontsize=15,
        weight="bold", color=TXT)
caja(ax, 0.01, 0.58, 0.17, 0.25, f"EXTRACCIÓN\nCatastro Turístico\nMINTUR · XLSX\n{fmt(C['catastro_leidas'])} filas", AZUL)
caja(ax, 0.01, 0.17, 0.17, 0.25, f"EXTRACCIÓN\nESI 2024 · INEC\nCSV dentro de ZIP\n{fmt(C['esi_leidas'])} filas\n(lectura por trozos)", ARENA)
caja(ax, 0.22, 0.52, 0.25, 0.37,
     "TRANSFORMACIÓN catastro\n"
     f"− {C['catastro_dup_exactos']} duplicados exactos\n"
     f"− {C['catastro_dup_numero_registro']} colisiones de N.º de registro\n"
     "trim, blancos y rellenos → nulo\n"
     "código a 3 dígitos · HTML removido\n"
     f"categoría {C['distintos_categoria_norm'][0]}→{C['distintos_categoria_norm'][1]} · "
     f"actividad {C['distintos_actividad_grupo'][0]}→{C['distintos_actividad_grupo'][1]}\n"
     f"= {fmt(C['catastro_final'])} establecimientos", AZUL, size=8)
caja(ax, 0.22, 0.08, 0.25, 0.37,
     "TRANSFORMACIÓN ESI\n"
     "filtro Entrada + Extranjero + Turismo\n"
     f"= {fmt(C['esi_filtradas'])} movimientos\n"
     "'Sin especificar' → ausente\n"
     "vía de transporte y mes estandarizados\n"
     f"agregado a {fmt(C['filas_salida']['hecho_llegadas_turismo_2024'])} filas", ARENA, size=8)
caja(ax, 0.52, 0.30, 0.2, 0.37,
     "INTEGRACIÓN\nclave = MAYÚSCULAS\nsin tildes ni espacios\n\nLEFT JOIN catastro → ESI\nprovincia (24) y\ncantón (212)\n\nsin claves huérfanas", VERDE,
     borde="#2e6b4a", size=8.5)
caja(ax, 0.77, 0.52, 0.22, 0.37,
     "CARGA\ndatos_resultantes/\n6 archivos CSV\n+ turismo_bi.sqlite\n(6 tablas)", GRIS, size=8.5)
caja(ax, 0.77, 0.08, 0.22, 0.37, "VALIDACIÓN\n03_validar.py\n23 comprobaciones\nautomáticas\n(totales, claves,\nformatos, SQL)", VERDE,
     borde="#2e6b4a", size=8.5)
for a in [(0.18, 0.70, 0.22, 0.70), (0.18, 0.30, 0.22, 0.27), (0.47, 0.70, 0.52, 0.58),
          (0.47, 0.27, 0.52, 0.39), (0.72, 0.55, 0.77, 0.68), (0.88, 0.52, 0.88, 0.45)]:
    flecha(ax, *a)
ax.text(0.5, 0.01, "Limitación: la provincia del ESI es la del puesto de control migratorio, no el destino del viaje.",
        ha="center", fontsize=8.5, color="#555")
fig.savefig(OUT / "fig_flujo_etl.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# ---------- Esquema estrella del Data Mart propuesto ----------
fig, ax = plt.subplots(figsize=(11, 6.2))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.text(0.5, 0.97, "Data Mart de turismo propuesto: dos estrellas con dimensiones compartidas", ha="center", fontsize=14, weight="bold", color=TXT)
caja(ax, 0.06, 0.62, 0.24, 0.26, "dim_tiempo\n─────────\nid_tiempo (PK)\nanio · mes · trimestre", AZUL)
caja(ax, 0.06, 0.12, 0.24, 0.30, "dim_puesto_control\n─────────\nid_jefatura (PK)\nnombre · tipo (aeropuerto,\nfrontera, puerto)\nvía de transporte", AZUL)
caja(ax, 0.70, 0.62, 0.26, 0.26, "dim_geografia\n─────────\ncod_dpa (PK)\nprovincia · cantón\ntiene_jefatura_migracion", AZUL)
caja(ax, 0.70, 0.12, 0.26, 0.30, "dim_tipo_establecimiento\n─────────\nid_tipo (PK)\nactividad_grupo\nclasificación · categoría", AZUL)
caja(ax, 0.37, 0.56, 0.26, 0.32, "hecho_llegadas_turismo\n─────────\nid_tiempo · cod_dpa\nid_jefatura · cont_residencia\nllegadas (métrica)", VERDE, borde="#2e6b4a")
caja(ax, 0.37, 0.10, 0.26, 0.32, "hecho_oferta_turistica\n─────────\nid_corte · cod_dpa\nid_tipo · estado_registro\nestablecimientos (métrica)", VERDE, borde="#2e6b4a")
for a in [(0.30, 0.75, 0.37, 0.75), (0.30, 0.27, 0.37, 0.66), (0.70, 0.75, 0.63, 0.75),
          (0.70, 0.70, 0.63, 0.35), (0.70, 0.27, 0.63, 0.27), (0.30, 0.70, 0.37, 0.30)]:
    flecha(ax, *a)
ax.text(0.5, 0.02, "Ambos hechos comparten las dimensiones conformadas de geografía y tiempo (constelación de hechos).",
        ha="center", fontsize=8.5, color="#555")
fig.savefig(OUT / "fig_esquema_estrella.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("Figuras generadas en", OUT)
