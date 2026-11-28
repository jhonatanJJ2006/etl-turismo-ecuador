"""Funciones y catálogos compartidos por los scripts del ETL."""
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FUENTE = RAIZ / "datos_fuente"
RESULT = RAIZ / "datos_resultantes"
EVID = RAIZ / "evidencias"

CATASTRO_XLSX = FUENTE / "1era-quincena-febrero-catastro-nacional-2025-banecuador.xlsx"
ESI_ZIP = FUENTE / "esi_2024.zip"
ESI_CSV = "esi_2024.csv"


def clave(texto):
    """Clave de enlace: sin espacios sobrantes, MAYÚSCULAS y sin tildes (SUCUMBÍOS / Sucumbios -> SUCUMBIOS)."""
    if texto is None or texto != texto:  # None o NaN
        return None
    t = unicodedata.normalize("NFKD", str(texto))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().upper() or None


# Código DPA (INEC) de las 24 provincias, indexado por su clave normalizada.
DPA_PROVINCIA = {
    "AZUAY": "01", "BOLIVAR": "02", "CANAR": "03", "CARCHI": "04", "COTOPAXI": "05",
    "CHIMBORAZO": "06", "EL ORO": "07", "ESMERALDAS": "08", "GUAYAS": "09", "IMBABURA": "10",
    "LOJA": "11", "LOS RIOS": "12", "MANABI": "13", "MORONA SANTIAGO": "14", "NAPO": "15",
    "PASTAZA": "16", "PICHINCHA": "17", "TUNGURAHUA": "18", "ZAMORA CHINCHIPE": "19",
    "GALAPAGOS": "20", "SUCUMBIOS": "21", "ORELLANA": "22",
    "SANTO DOMINGO DE LOS TSACHILAS": "23", "SANTA ELENA": "24",
}

MESES = {m: i for i, m in enumerate(
    ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
     "Septiembre", "Octubre", "Noviembre", "Diciembre"], start=1)}

# Equivalencias del nomenclador del catastro (versiones antiguas y nuevas del mismo concepto).
ACTIVIDAD_GRUPO = {
    "ALIMENTOS, BEBIDAS Y ENTRETENIMIENTO": "ALIMENTOS Y BEBIDAS",
    "ALIMENTOS Y BEBIDAS": "ALIMENTOS Y BEBIDAS",
    "ALOJAMIENTO": "ALOJAMIENTO",
    "OPERACIÓN E INTERMEDIACIÓN": "AGENCIAMIENTO E INTERMEDIACIÓN",
    "AGENCIAMIENTO TURÍSTICO": "AGENCIAMIENTO E INTERMEDIACIÓN",
    "TRANSPORTE TURÍSTICO": "TRANSPORTE TURÍSTICO",
    "ORGANIZADORES DE EVENTOS, CONGRESOS Y CONVENCIONES": "EVENTOS Y CONVENCIONES",
    "ORGANIZADORES DE EVENTOS, CONGRESOS Y CONVENCIONES, REUNIONES, INCENTIVOS, CONFERENCIAS, FERIAS Y EXHIBICIONES": "EVENTOS Y CONVENCIONES",
    "CENTROS DE CONVENCIONES, SALAS DE RECEPCIONES Y BANQUETES": "EVENTOS Y CONVENCIONES",
    "PARQUES DE ATRACCIONES ESTABLES": "PARQUES Y RECREACIÓN",
    "PARQUES TEMÁTICOS Y ATRACCIONES ESTABLES": "PARQUES Y RECREACIÓN",
    "BALNEARIOS, TERMAS Y CENTROS DE RECREACIÓN TURÍSTICA": "PARQUES Y RECREACIÓN",
    "CENTROS DE TURISMO COMUNITARIO": "TURISMO COMUNITARIO",
}

CLASIFICACION_EQUIV = {
    "BALNEARIOS": "BALNEARIO",
    "TERMAS": "TERMA",
    "CENTROS DE CONVENCIONES": "CENTRO DE CONVENCIONES",
    "PARQUES DE ATRACCIONES ESTABLES": "PARQUE DE ATRACCIONES ESTABLES",
    "TERRESTRE": "TRANSPORTE TERRESTRE",
    "AÉREO": "TRANSPORTE AÉREO",
    "CENTROS DE TURISMO COMUNITARIO": "CENTRO DE TURISMO COMUNITARIO",
    "CENTRO TURÍSTICO COMUNITARIO": "CENTRO DE TURISMO COMUNITARIO",
    "ORGANIZADOR DE EVENTOS, CONGRESOS Y CONVENCIONES": "ORGANIZADOR DE EVENTOS",
}

def categoria_norm(valor):
    """Unifica las grafías de categoría: '(2) Dos tenedores', 'TERCERA / 2 TENEDORES' -> '2 TENEDORES', etc."""
    k = clave(valor)
    if k is None:
        return "SIN CATEGORIA"
    m = re.search(r"(\d)\)?\s*(?:[A-Z]+\s+)?(ESTRELLA|TENEDOR|TAZA|COPA)", k)
    if m:
        n, unidad = int(m.group(1)), m.group(2)
        return f"{n} {unidad}{('ES' if unidad == 'TENEDOR' else 'S') if n > 1 else ''}"
    if k in ("UNICA", "CATEGORIA UNICA"):
        return "CATEGORIA UNICA"
    m = re.fullmatch(r"(?:CATEGORIA )?(UNO|DOS)", k)
    if m:
        return f"CATEGORIA {m.group(1)}"
    return k


if __name__ == "__main__":  # autocomprobación rápida
    assert clave("  Sucumbios ") == clave("SUCUMBÍOS") == "SUCUMBIOS"
    assert clave("CAÑAR") == "CANAR" and clave(None) is None and clave(float("nan")) is None
    assert categoria_norm("(2) Dos tenedores") == categoria_norm("TERCERA / 2 TENEDORES") == "2 TENEDORES"
    assert categoria_norm("1 ESTRELLAS") == categoria_norm("1 Estrella") == "1 ESTRELLA"
    assert categoria_norm("ÙNICA") == categoria_norm("Categoría única") == "CATEGORIA UNICA"
    assert categoria_norm("UNO") == categoria_norm("Categoría Uno") == "CATEGORIA UNO"
    assert categoria_norm(None) == "SIN CATEGORIA"
    assert len(DPA_PROVINCIA) == 24 and len(set(DPA_PROVINCIA.values())) == 24
    print("normalizar.py: autocomprobaciones OK")
