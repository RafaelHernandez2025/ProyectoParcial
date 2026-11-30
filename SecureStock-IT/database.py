import numpy as np
import pandas as pd
import pymssql

DB_CONFIG = {
    "server": "ASUSRAFA\\SQLEXPRES2025",
    "user": "Rafael_Hernandez",
    "password": "123456789.",
    "database": "GestionIT",
}


def conectar_db():
    """Establece la conexión con SQL Server."""
    try:
        return pymssql.connect(**DB_CONFIG)
    except Exception as e:
        print(f"Aviso de conexión a SQL Server: {e}")
        return None


def _normalizar_df(df):
  """Asegura que existan tanto los nombres de las vistas como los de la tabla."""
  if df.empty:
    return df

  renombres = {
      "IDprod": "id_producto",
      "nombreProd": "modelo",
      "costoprod": "precio",
  }
  for origen, destino in renombres.items():
    if origen in df.columns and destino not in df.columns:
      df[destino] = df[origen]
    elif destino in df.columns and origen not in df.columns:
      df[origen] = df[destino]

  if "descripcion" not in df.columns:
    df["descripcion"] = ""

  return df


def obtener_inventario_analitico():
  """Extrae productos de la BD (o respaldo) y calcula alerta de merma con NumPy."""
  conn = conectar_db()
  if not conn:
    data = {
        "IDprod": [1, 2, 3, 4, 5],
        "nombreProd": [
            "RTX 4070 Ti",
            "Ryzen 9 7900X",
            "SSD NVMe 2TB",
            "RAM 16GB DDR5",
            "Fuente 850W Gold",
        ],
        "costoprod": [850.00, 420.00, 150.00, 80.00, 120.00],
        "existencias": [2, 15, 4, 30, 1],
        "descripcion": [
            "NVIDIA RTX 4070 Ti de 12GB",
            "Procesador AMD Ryzen 9 7900X",
            "Memoria SSD NVMe 2TB",
            "Memoria RAM 16GB DDR5",
            "Fuente de poder 850W 80+ Gold",
        ],
    }
    df = pd.DataFrame(data)
  else:
    try:
      query = (
          "SELECT IDprod, nombreProd, costoprod, existencias, descripcion FROM"
          " productos"
      )
      df = pd.read_sql(query, conn)
    except Exception as e:
      print(f"Error al consultar inventario analítico: {e}")
      df = pd.DataFrame(
          columns=[
              "IDprod",
              "nombreProd",
              "costoprod",
              "existencias",
              "descripcion",
          ]
      )
    finally:
      conn.close()

  df = _normalizar_df(df)

  if not df.empty and "existencias" in df.columns:
    media_stock = np.mean(df["existencias"])
    df["estado_alerta"] = np.where(
        df["existencias"] < (media_stock * 0.4),
        "CRÍTICO / Riesgo de Merma",
        "Estable",
    )
  else:
    df["estado_alerta"] = "Sin datos"

  return df