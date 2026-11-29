import pandas as pd
from flask import Flask, redirect, render_template, request, url_for
import pymssql

app = Flask(__name__)


def conectar_db():
  """Establece la conexión con la base de datos SQL Server."""
  try:
    conn = pymssql.connect(
        server="ASUSRAFA\\SQLEXPRES2025",
        user="Rafael_Hernandez",
        password="123456789",
        database="GestionIT",
    )
    return conn
  except Exception as e:
    print(f"Aviso de conexión: {e}")
    return None


def obtenerproducto(id_prod):
  """Obtiene un solo producto por su ID."""
  conn = conectar_db()
  if conn is None:
    return None

  try:
    with conn.cursor(as_dict=True) as cursor:
      query = (
          "SELECT IDprod, nombreProd, costoprod, existencias, descripcion FROM"
          " productos WHERE IDprod = %s"
      )
      cursor.execute(query, (id_prod,))
      producto = cursor.fetchone()
    return producto
  except Exception as e:
    print(f"Error al buscar producto {id_prod}: {e}")
    return None
  finally:
    conn.close()


def insertar(IDprod, nombre_prod, costo_prod, existencias, descripcion):
  """Inserta un nuevo producto en la tabla productos."""
  conn = conectar_db()
  if conn is None:
    return False

  try:
    with conn.cursor() as cursor:
      query = """
                INSERT INTO productos (
                   IDprod ,nombreProd , costoprod, existencias, descripcion
                )
                VALUES (%s, %s, %s, %s, %s)
            """
      cursor.execute(
          query, (IDprod, nombre_prod, costo_prod, existencias, descripcion)
      )
    conn.commit()
    return True
  except Exception as e:
    conn.rollback()
    print(f"No se pudo insertar este dato, inténtalo de nuevo: {e}")
    return False
  finally:
    conn.close()


def actualizarProducto(id_prod, nombre_prod, costo_prod, existencias, descripcion):
  """Actualiza un producto existente por su IDprod."""
  conn = conectar_db()
  if conn is None:
    return False

  try:
    with conn.cursor() as cursor:
      query = (
          "UPDATE productos SET nombreProd = %s, costoprod = %s,"
          " existencias = %s, descripcion = %s WHERE IDprod = %s"
      )
      cursor.execute(
          query,
          (nombre_prod, costo_prod, existencias, descripcion, id_prod),
      )
    conn.commit()
    return True
  except Exception as e:
    conn.rollback()
    print(f"Error al actualizar producto {id_prod}: {e}")
    return False
  finally:
    conn.close()


def obtener_productos(filtro=""):
  """Obtiene todos los productos o filtra por IDprod o nombreProd."""
  conn = conectar_db()
  if conn is None:
    return []

  try:
    with conn.cursor(as_dict=True) as cursor:
      if filtro:
        query = (
            "SELECT IDprod, nombreProd, costoprod, existencias, descripcion"
            " FROM productos WHERE CAST(IDprod AS VARCHAR) LIKE %s OR nombreProd"
            " LIKE %s ORDER BY IDprod"
        )
        patron = f"%{filtro}%"
        cursor.execute(query, (patron, patron))
      else:
        query = (
            "SELECT IDprod, nombreProd, costoprod, existencias, descripcion"
            " FROM productos ORDER BY IDprod"
        )
        cursor.execute(query)
      return cursor.fetchall()
  except Exception as e:
    print(f"Error al consultar productos: {e}")
    return []
  finally:
    conn.close()

def eliminar(id_prod):
  """Elimina un producto por su IDprod."""
  conn = conectar_db()
  if conn is None:
    return False

  try:
    with conn.cursor() as cursor:
      cursor.execute("DELETE FROM productos WHERE IDprod = %s", (id_prod,))
    conn.commit()
    return cursor.rowcount > 0
  except Exception as e:
    conn.rollback()
    print(f"Error al eliminar producto {id_prod}: {e}")
    return False
  finally:
    conn.close()

@app.route("/delete", methods=["POST"])
def delete():
  try:
    id_prod = int(request.form["IDprod"])
  except (KeyError, ValueError) as e:
    return f"ID inválido para eliminar: {e}", 400

  if eliminar(id_prod):
    return redirect(url_for("index"))
  return "No se encontró o no se pudo eliminar el producto", 404

@app.route("/", methods=["GET"])
def index():
  q = request.args.get("q", "").strip()
  edit_id = request.args.get("edit", type=int)
  products = obtener_productos(q)

  selected = None
  if edit_id is not None:
    selected = obtenerproducto(edit_id)
  elif q and products:
    # Si q es un número y coincide con un IDprod, úsalo; si no, toma el primer match
    if q.isdigit():
      coincidencia_id = next(
          (p for p in products if str(p["IDprod"]) == q), None
      )
      selected = coincidencia_id or products[0]
    else:
      selected = products[0]

  return render_template(
      "Crud.html", products=products, q=q, selected=selected
  )


@app.route("/create", methods=["POST"])
def create():
  try:
    IDprod = int(request.form["IDprod"])
    nombre_prod = request.form["nombreProd"]
    costo_prod = float(request.form["costoprod"])
    existencias = int(request.form["existencias"])
    descripcion = request.form.get("descripcion", "")
  except ValueError as e:
    return f"Error de formato en los campos: {e}", 400

  ok = insertar(IDprod, nombre_prod, costo_prod, existencias, descripcion)
  if ok:
    return redirect(url_for("index"))
  return "No se pudo guardar el producto (revisa la terminal)", 500


@app.route("/update", methods=["POST"])
def update():
  id_prod = int(request.form["IDprod"])
  nombre_prod = request.form["nombreProd"]
  costo_prod = float(request.form["costoprod"])
  existencias = int(request.form["existencias"])
  descripcion = request.form.get("descripcion", "")

  ok = actualizarProducto(
      id_prod, nombre_prod, costo_prod, existencias, descripcion
  )
  if ok:
    return redirect(url_for("index"))
  return "No se pudo actualizar el producto", 500


if __name__ == "__main__":
  app.run(debug=True)