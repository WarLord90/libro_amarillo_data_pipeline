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
# 📘 CARGA DE ARCHIVO EXCEL
# ----------------------------------------------------------

ruta_excel = Path("data/data.xlsx")
df = pd.read_excel(ruta_excel)

print("✅ Archivo cargado correctamente\n")
print("Número de filas:", len(df))
print("\nColumnas del archivo:\n", df.columns.tolist())
print("\nPrimeras filas:")

# Normalizar los nombres de las columnas
df.columns = (
    df.columns.str.strip()
              .str.upper()
              .str.replace(" ", "_")
              .str.replace(".", "")
)

# Filtrar solo las incidencias "NO IDENTIFICADO"
df_no_identificado = df[df["INCIDENCIA"] == "NO IDENTIFICADO"]

print(f"\n🔹 Registros con incidencia 'NO IDENTIFICADO': {len(df_no_identificado)}")
print(df_no_identificado.head(10)[["NO_SERIE", "INCIDENCIA", "VLA_VEHÍCULOS", "VLA_CORRECTO"]])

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

# Crear lista de series
series = df_no_identificado["NO_SERIE"].dropna().unique().tolist()
series_str = ",".join([f"'{s}'" for s in series])

# ----------------------------------------------------------
# 🧩 NUEVA CONSULTA SQL
# ----------------------------------------------------------
query = f"""
SELECT 
    CDE_NO_SERIE,
    TES_DESCRIPCION,
    CDE_CLA_LAY_ID,
    CLA_PRECIO_COMPRA
FROM COMPRAS_DETALLES CDE
LEFT JOIN TIPOS_ESTATUS TES ON TES.TES_ID = CDE.CDE_TES_ID
LEFT JOIN CARGAS_LIBRO_AMARILLO_DETALLES LA ON LA.CLA_LAY_ID = CDE.CDE_CLA_LAY_ID AND LA.CLA_VALIDO = 1 
WHERE CDE_NO_SERIE IN ({series_str})
"""

# Ejecutar consulta
with pyodbc.connect(conexion_sql) as conn:
    df_sql = pd.read_sql(query, conn)

print("\n✅ Datos obtenidos de SQL Server:")
print(df_sql.head())
print("\nTotal registros SQL:", len(df_sql))

# ----------------------------------------------------------
# 🔍 UNIÓN ENTRE EXCEL Y SQL (CON SUFIJO _SQL)
# ----------------------------------------------------------

df_sql.columns = df_sql.columns.str.strip().str.upper()

df_no_identificado["NO_SERIE"] = (
    df_no_identificado["NO_SERIE"].astype(str).str.strip().str.upper()
)
df_sql["CDE_NO_SERIE"] = (
    df_sql["CDE_NO_SERIE"].astype(str).str.strip().str.upper()
)

print("\n✅ Números de serie normalizados correctamente.")

df_union = pd.merge(
    df_no_identificado,
    df_sql.add_suffix("_SQL"),
    how="left",
    left_on="NO_SERIE",
    right_on="CDE_NO_SERIE_SQL"
)

df_union["APARECE_EN_BD"] = df_union["CDE_NO_SERIE_SQL"].apply(
    lambda x: "APARECE" if pd.notna(x) else "NO_APARECE"
)

total = len(df_union)
aparecen = (df_union["APARECE_EN_BD"] == "APARECE").sum()
no_aparecen = (df_union["APARECE_EN_BD"] == "NO_APARECE").sum()

print("\n📊 RESUMEN DE COBERTURA")
print(f"Total series en Excel (NO IDENTIFICADO): {total}")
print(f"✅ Aparecen en BD: {aparecen}")
print(f"❌ No aparecen en BD: {no_aparecen}")

# ----------------------------------------------------------
# 📋 REORDENAR COLUMNAS PARA COMPARAR LADO A LADO
# ----------------------------------------------------------

columnas_ordenadas = [
    "NO_SERIE", "CDE_NO_SERIE_SQL",
    "ESTATUS", "TES_DESCRIPCION_SQL",
    "VLA_VEHÍCULOS", "CLA_PRECIO_COMPRA_SQL",
    "INCIDENCIA",
    "CDE_CLA_LAY_ID_SQL",
    "APARECE_EN_BD"
]

columnas_finales = [c for c in columnas_ordenadas if c in df_union.columns]

df_union = df_union[columnas_finales + [c for c in df_union.columns if c not in columnas_finales]]

ruta_salida_final = "outputs/comparativo_lado_a_lado.xlsx"
df_union.to_excel(ruta_salida_final, index=False)

print(f"\n💾 Archivo comparativo final generado en: {ruta_salida_final}")
