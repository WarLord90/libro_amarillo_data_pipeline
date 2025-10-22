import pandas as pd
from pathlib import Path
import pyodbc
from dotenv import load_dotenv
import os

# ----------------------------------------------------------
# ⚙️ CARGA VARIABLES DE ENTORNO
# ----------------------------------------------------------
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

# Normalizar nombres de columnas
df.columns = (
    df.columns.str.strip()
              .str.upper()
              .str.replace(" ", "_")
              .str.replace(".", "")
)

# Filtrar solo “NO IDENTIFICADO”
df_no_identificado = df[df["INCIDENCIA"] == "NO IDENTIFICADO"]
print(f"\n🔹 Registros con incidencia 'NO IDENTIFICADO': {len(df_no_identificado)}")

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
# 🧩 CONSULTA SQL
# ----------------------------------------------------------
query = f"""
SELECT 
    CDE_NO_SERIE,
    TES_DESCRIPCION,
    CDE_CLA_LAY_ID,
    CDE_PRECIO_LIBRO_AMARILLO AS CLA_PRECIO_COMPRA
FROM COMPRAS_DETALLES CDE
LEFT JOIN TIPOS_ESTATUS TES ON TES.TES_ID = CDE.CDE_TES_ID
LEFT JOIN CARGAS_LIBRO_AMARILLO_DETALLES LA 
    ON LA.CLA_LAY_ID = CDE.CDE_CLA_LAY_ID
    AND LA.CLA_VALIDO = 1
WHERE CDE_NO_SERIE IN ({series_str})
"""

with pyodbc.connect(conexion_sql) as conn:
    df_sql = pd.read_sql(query, conn)

print("\n✅ Datos obtenidos de SQL Server:")
print(df_sql.head())
print("\nTotal registros SQL:", len(df_sql))

# ----------------------------------------------------------
# 🔍 UNIÓN ENTRE EXCEL Y SQL
# ----------------------------------------------------------
df_sql.columns = df_sql.columns.str.strip().str.upper()

df_no_identificado["NO_SERIE"] = df_no_identificado["NO_SERIE"].astype(str).str.strip().str.upper()
df_sql["CDE_NO_SERIE"] = df_sql["CDE_NO_SERIE"].astype(str).str.strip().str.upper()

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

# ----------------------------------------------------------
# 🧮 COMPARACIÓN DE ID (EXCEL VS BD)
# ----------------------------------------------------------
if "ID" in df_union.columns:
    df_union["RESULTADO_ID"] = df_union.apply(
        lambda x: (
            "SIN_VALOR_BD"
            if pd.isna(x.get("CDE_CLA_LAY_ID_SQL"))
            else "CORRECTO"
            if str(x.get("ID")).strip() == str(x.get("CDE_CLA_LAY_ID_SQL")).strip()
            else "INCORRECTO"
        ),
        axis=1
    )
else:
    df_union["RESULTADO_ID"] = "SIN_COLUMNA_ID_EXCEL"

# ----------------------------------------------------------
# ⚖️ COMPARACIÓN DE PRECIO (EXCEL VS BD)
# ----------------------------------------------------------
if "VLA_CORRECTO" in df_union.columns and "CLA_PRECIO_COMPRA_SQL" in df_union.columns:
    df_union["RESULTADO_PRECIO"] = df_union.apply(
        lambda x: (
            "SIN_VALOR_BD"
            if pd.isna(x.get("CLA_PRECIO_COMPRA_SQL"))
            else "SIN_VALOR_EXCEL"
            if pd.isna(x.get("VLA_CORRECTO"))
            else "IGUAL"
            if round(float(x.get("VLA_CORRECTO")), 2) == round(float(x.get("CLA_PRECIO_COMPRA_SQL")), 2)
            else "DESIGUAL"
        ),
        axis=1
    )
else:
    df_union["RESULTADO_PRECIO"] = "COLUMNAS_NO_ENCONTRADAS"


# ----------------------------------------------------------
# 📋 ORDEN FINAL DE COLUMNAS
# ----------------------------------------------------------
columnas_ordenadas = [
    "NO_SERIE", "CDE_NO_SERIE_SQL",
    "ID", "CDE_CLA_LAY_ID_SQL", "RESULTADO_ID",
    "ESTATUS", "TES_DESCRIPCION_SQL",
    "VLA_VEHÍCULOS", "CLA_PRECIO_COMPRA_SQL", "RESULTADO_PRECIO",
    "INCIDENCIA", "APARECE_EN_BD"
]

columnas_finales = [c for c in columnas_ordenadas if c in df_union.columns]
df_union = df_union[columnas_finales + [c for c in df_union.columns if c not in columnas_finales]]

# ----------------------------------------------------------
# 💾 EXPORTAR RESULTADO
# ----------------------------------------------------------
ruta_salida_final = "outputs/comparativo_id_lado_a_lado.xlsx"
Path("outputs").mkdir(exist_ok=True)

df_union.to_excel(ruta_salida_final, index=False)

print(f"\n💾 Archivo comparativo final generado en: {ruta_salida_final}")
