import pandas as pd
from pathlib import Path
import pyodbc
from dotenv import load_dotenv
import os

# Cargar variables del archivo .env
load_dotenv()

DB_DRIVER = os.getenv("DB_DRIVER")
DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
# ----------------------------------------------------------
# 📘 CARGA DE ARCHIVO EXCEL (FME)
# ----------------------------------------------------------

ruta_excel = Path("data/data.xlsx")
df = pd.read_excel(ruta_excel)

print("✅ Archivo cargado correctamente\n")
print("Número de filas:", len(df))
print("\nColumnas del archivo:\n", df.columns.tolist())

# Normalizar nombres de columnas
df.columns = (
    df.columns.str.strip()
              .str.upper()
              .str.replace(" ", "_")
              .str.replace(".", "")
)

# ----------------------------------------------------------
# 🔎 FILTRO POR FME (auto-detección de la columna)
# ----------------------------------------------------------
def filtrar_por_fme(df_norm: pd.DataFrame) -> pd.DataFrame:
    # columnas candidatas típicas donde puede venir el tipo
    candidatos = [
        "TIPO", "TIPO_CALCULO", "ORIGEN", "FUENTE", "METODO",
        "CATEGORIA", "PROCEDENCIA", "FUENTE_VLA", "INCIDENCIA"
    ]
    candidatos = [c for c in candidatos if c in df_norm.columns]

    for col in candidatos:
        serie_texto = df_norm[col].astype(str).str.upper().str.strip()
        if serie_texto.str.contains("FME").any():
            filtrado = df_norm[serie_texto.str.contains("FME")].copy()
            print(f"\n🔹 Filtro FME aplicado en la columna: {col}")
            print(f"Registros FME encontrados: {len(filtrado)}")
            return filtrado

    # Si no encontró ninguna columna con 'FME', no filtra y avisa
    print("\n⚠️ No se encontró una columna con el valor 'FME'. Se usará el Excel completo sin filtrar.")
    return df_norm.copy()

df_fme = filtrar_por_fme(df)

# Mostrar algunas columnas clave si existen
cols_preview = [c for c in ["NO_SERIE", "VLA_VEHÍCULOS", "VLA_CORRECTO"] if c in df_fme.columns]
if cols_preview:
    print("\nVista previa FME:")
    print(df_fme.head(10)[cols_preview])

# ----------------------------------------------------------
# 🗄️ CONEXIÓN A SQL SERVER
# ----------------------------------------------------------
if not all([DB_DRIVER, DB_SERVER, DB_NAME, DB_USER, DB_PASS]):
    raise EnvironmentError("⚠️ Faltan variables de entorno. Verifica tu archivo .env.")

conexion_sql = (
    f"DRIVER={{{DB_DRIVER}}};"
    f"SERVER={DB_SERVER};"
    f"DATABASE={DB_NAME};"
    f"UID={DB_USER};"
    f"PWD={DB_PASS};"
)

# Crear lista de series desde el Excel
if "NO_SERIE" not in df_fme.columns:
    raise KeyError("No se encontró la columna 'NO_SERIE' en el Excel para consultar en BD.")

series = df_fme["NO_SERIE"].dropna().astype(str).str.strip().str.upper().unique().tolist()
if not series:
    raise ValueError("No hay números de serie para consultar. Revisa el filtro FME en el Excel.")
series_str = ",".join([f"'{s}'" for s in series])

# ----------------------------------------------------------
# 🧩 CONSULTA SQL (FME – SOLO LECTURA, SIN EXEC DEL SP)
# ----------------------------------------------------------
query = f"""
SELECT 
    CDE.CDE_NO_SERIE,
    TES.TES_DESCRIPCION,
    CDE.CDE_CLA_LAY_ID,
    CDE.CDE_CALCULO_FME_UNIDAD AS VLA_VEHICULOS,
    (CDE.CDE_CALCULO_FME_UNIDAD + CDE.CDE_CALCULO_FME_EQUIPAMIENTO) AS VLA_CORRECTO,
    CDE.CDE_CALCULO_FME_EQUIPAMIENTO,
    CDE.CDE_PORCENTAJE_FME_UNIDAD,
    CDE.CDE_PORCENTAJE_FME_EQUIPO
FROM COMPRAS_DETALLES CDE
LEFT JOIN TIPOS_ESTATUS TES ON TES.TES_ID = CDE.CDE_TES_ID
WHERE UPPER(CDE.CDE_NO_SERIE) IN ({series_str})
"""

# ----------------------------------------------------------
# 📥 LECTURA DE DATOS DESDE SQL SERVER
# ----------------------------------------------------------
with pyodbc.connect(conexion_sql) as conn:
    df_sql = pd.read_sql(query, conn)

print("\n✅ Datos obtenidos de SQL Server:")
print(df_sql.head())
print("\nTotal registros SQL:", len(df_sql))

# ----------------------------------------------------------
# 🔍 UNIÓN ENTRE EXCEL Y SQL (CON SUFIJO _SQL)
# ----------------------------------------------------------
df_sql.columns = df_sql.columns.str.strip().str.upper()

# Normalizar NO_SERIE para empatar
df_fme["NO_SERIE"] = df_fme["NO_SERIE"].astype(str).str.strip().str.upper()
df_sql["CDE_NO_SERIE"] = df_sql["CDE_NO_SERIE"].astype(str).str.strip().str.upper()

print("\n✅ Números de serie normalizados correctamente.")

df_union = pd.merge(
    df_fme,
    df_sql.add_suffix("_SQL"),
    how="left",
    left_on="NO_SERIE",
    right_on="CDE_NO_SERIE_SQL"
)

df_union["APARECE_EN_BD"] = df_union["CDE_NO_SERIE_SQL"].apply(
    lambda x: "APARECE" if pd.notna(x) else "NO_APARECE"
)

# ----------------------------------------------------------
# 📊 RESUMEN DE COBERTURA
# ----------------------------------------------------------
total = len(df_union)
aparecen = (df_union["APARECE_EN_BD"] == "APARECE").sum()
no_aparecen = (df_union["APARECE_EN_BD"] == "NO_APARECE").sum()

print("\n📊 RESUMEN DE COBERTURA")
print(f"Total series FME en Excel: {total}")
print(f"✅ Aparecen en BD: {aparecen}")
print(f"❌ No aparecen en BD: {no_aparecen}")

# ----------------------------------------------------------
# 📋 REORDENAR COLUMNAS PARA COMPARAR LADO A LADO
# ----------------------------------------------------------
columnas_ordenadas = [
    "NO_SERIE", "CDE_NO_SERIE_SQL",
    "ESTATUS", "TES_DESCRIPCION_SQL",
    "VLA_VEHÍCULOS", "VLA_VEHICULOS_SQL",
    "VLA_CORRECTO", "VLA_CORRECTO_SQL",
    "CDE_CALCULO_FME_EQUIPAMIENTO_SQL",
    "CDE_PORCENTAJE_FME_UNIDAD_SQL", "CDE_PORCENTAJE_FME_EQUIPO_SQL",
    "CDE_CLA_LAY_ID_SQL",
    "APARECE_EN_BD"
]
columnas_finales = [c for c in columnas_ordenadas if c in df_union.columns]
df_union = df_union[columnas_finales + [c for c in df_union.columns if c not in columnas_finales]]

# ----------------------------------------------------------
# 💾 EXPORTAR RESULTADO FINAL (REPORTE FME)
# ----------------------------------------------------------
ruta_base = Path(__file__).resolve().parent
ruta_salida_final = ruta_base / "outputs" / "comparativo_lado_a_lado_fme.xlsx"

df_union.to_excel(ruta_salida_final, index=False)
print(f"\n💾 Archivo comparativo FME generado en: {ruta_salida_final}")
