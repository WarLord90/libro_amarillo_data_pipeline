import pandas as pd
from pathlib import Path
import pyodbc
from dotenv import load_dotenv
import os

# ----------------------------------------------------------
# 🔧 CARGAR VARIABLES DE ENTORNO (.env)
# ----------------------------------------------------------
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
# 🔎 FILTRO POR INCIDENCIA = FME
# ----------------------------------------------------------
if "INCIDENCIA" not in df.columns:
    raise KeyError("No se encontró la columna 'INCIDENCIA' en el archivo Excel.")

df_fme = df[df["INCIDENCIA"].astype(str).str.upper().str.strip() == "FME"].copy()
print(f"\n🔹 Registros con INCIDENCIA = 'FME': {len(df_fme)}")

# Mostrar algunas columnas clave si existen
cols_preview = [c for c in ["NO_SERIE", "INCIDENCIA", "VLA_VEHÍCULOS", "VLA_CORRECTO"] if c in df_fme.columns]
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
# 🧩 CONSULTA SQL (TRAER DATOS NECESARIOS PARA CÁLCULO)
# ----------------------------------------------------------
query = f"""
SELECT 
    CDE.CDE_NO_SERIE,
    CDE.CDE_ID,
    CDE.CDE_MDE_ID,
    CDE.CDE_PRECIO,
    CDE.CDE_IVA,
    TES.TES_DESCRIPCION,
    F.FME_PORCENTAJE_UNIDAD,
    F.FME_PORCENTAJE_EQUIPO,
    E.TotalEquipamiento
FROM COMPRAS_DETALLES CDE
LEFT JOIN TIPOS_ESTATUS TES ON TES.TES_ID = CDE.CDE_TES_ID
OUTER APPLY (
    SELECT TOP 1 
        FME_PORCENTAJE_UNIDAD, 
        FME_PORCENTAJE_EQUIPO
    FROM FACTOR_MANTENIMIENTO_EVALUACION FME
    WHERE FME.FME_MDE_ID = CDE.CDE_MDE_ID
    ORDER BY FME.FME_FECHA_REGISTRO DESC
) F
OUTER APPLY (
    SELECT 
        SUM((EAD_PRECIO + EAD_IVA) * EAD_CANTIDAD) AS TotalEquipamiento
    FROM EQUIPOS_ADICIONALES EA
    WHERE EA.EAD_CDE_ID = CDE.CDE_ID
) E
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
# 🧮 CALCULAR LA FÓRMULA DEL SP EN PYTHON
# ----------------------------------------------------------
df_sql["FME_PORCENTAJE_UNIDAD"] = df_sql["FME_PORCENTAJE_UNIDAD"].fillna(0)
df_sql["FME_PORCENTAJE_EQUIPO"] = df_sql["FME_PORCENTAJE_EQUIPO"].fillna(0)
df_sql["TotalEquipamiento"] = df_sql["TotalEquipamiento"].fillna(0)
df_sql["CDE_PRECIO"] = df_sql["CDE_PRECIO"].fillna(0)
df_sql["CDE_IVA"] = df_sql["CDE_IVA"].fillna(0)

df_sql["CALCULO_FME_SIMULADO"] = (
    (df_sql["CDE_PRECIO"] + df_sql["CDE_IVA"]) * df_sql["FME_PORCENTAJE_UNIDAD"]
    + df_sql["TotalEquipamiento"] * df_sql["FME_PORCENTAJE_EQUIPO"]
)

print("\n🧮 Cálculo del FME simulado completado:")
print(df_sql[["CDE_NO_SERIE", "CALCULO_FME_SIMULADO"]].head())

# ----------------------------------------------------------
# 🔍 UNIÓN ENTRE EXCEL Y SQL (CON SUFIJO _SQL)
# ----------------------------------------------------------
df_sql.columns = df_sql.columns.str.strip().str.upper()

df_fme["NO_SERIE"] = df_fme["NO_SERIE"].astype(str).str.strip().str.upper()
df_sql["CDE_NO_SERIE"] = df_sql["CDE_NO_SERIE"].astype(str).str.strip().str.upper()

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
# 📋 REORDENAR COLUMNAS PARA COMPARAR LADO A LADO
# ----------------------------------------------------------
columnas_ordenadas = [
    "NO_SERIE", "CDE_NO_SERIE_SQL",
    "TES_DESCRIPCION_SQL",
    "VLA_VEHÍCULOS", "VLA_VEHICULOS_SQL",
    "VLA_CORRECTO", "VLA_CORRECTO_SQL",
    "CALCULO_FME_SIMULADO_SQL",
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
