from database import conectar_db, obtener_inventario_analitico
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from iniciosession import auth

app = Flask(__name__)
app.secret_key = "SecureStock_IT_Ultra_Secret_Key_2026"
# Nuevo: Se registra el blueprint auth desde iniciosession.py para centralizar /login y /logout.
app.register_blueprint(auth)
# Nuevo: Se eliminan USUARIOS_SISTEMA y las rutas /login y /logout duplicadas en app.py porque ahora las gestiona el módulo auth.


# --- FUNCIONES AUXILIARES CRUD (SQL SERVER) ---
def _obtener_producto(id_prod):
  conn = conectar_db()
  if conn is None:
    return None
  try:
    with conn.cursor(as_dict=True) as cursor:
      cursor.execute(
          "SELECT IDprod, nombreProd, costoprod, existencias, descripcion FROM"
          " productos WHERE IDprod = %s",
          (id_prod,),
      )
      return cursor.fetchone()
  except Exception as e:
    print(f"Error al buscar producto {id_prod}: {e}")
    return None
  finally:
    conn.close()


def _obtener_productos(filtro=""):
  conn = conectar_db()
  if conn is None:
    df = obtener_inventario_analitico()
    registros = df.to_dict(orient="records")
    if filtro:
      f = filtro.lower()
      registros = [
          p
          for p in registros
          if f in str(p.get("IDprod", "")).lower()
          or f in str(p.get("nombreProd", "")).lower()
      ]
    return registros

  try:
    with conn.cursor(as_dict=True) as cursor:
      if filtro:
        patron = f"%{filtro}%"
        cursor.execute(
            "SELECT IDprod, nombreProd, costoprod, existencias, descripcion"
            " FROM productos WHERE CAST(IDprod AS VARCHAR) LIKE %s OR nombreProd"
            " LIKE %s ORDER BY IDprod",
            (patron, patron),
        )
      else:
        cursor.execute(
            "SELECT IDprod, nombreProd, costoprod, existencias, descripcion"
            " FROM productos ORDER BY IDprod"
        )
      return cursor.fetchall()
  except Exception as e:
    print(f"Error al consultar productos: {e}")
    return []
  finally:
    conn.close()


def _insertar_producto(id_prod, nombre_prod, costo_prod, existencias, descripcion):
  conn = conectar_db()
  if conn is None:
    return False
  try:
    with conn.cursor() as cursor:
      cursor.execute(
          "INSERT INTO productos (IDprod, nombreProd, costoprod, existencias,"
          " descripcion) VALUES (%s, %s, %s, %s, %s)",
          (id_prod, nombre_prod, costo_prod, existencias, descripcion),
      )
    conn.commit()
    return True
  except Exception as e:
    conn.rollback()
    print(f"Error al insertar producto: {e}")
    return False
  finally:
    conn.close()


def _actualizar_producto(
    id_prod, nombre_prod, costo_prod, existencias, descripcion
):
  conn = conectar_db()
  if conn is None:
    return False
  try:
    with conn.cursor() as cursor:
      cursor.execute(
          "UPDATE productos SET nombreProd = %s, costoprod = %s,"
          " existencias = %s, descripcion = %s WHERE IDprod = %s",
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


def _eliminar_producto(id_prod):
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


# --- RUTAS PRINCIPALES Y AUTENTICACIÓN ---
@app.route("/")
def index_publico():
  df = obtener_inventario_analitico()
  componentes = df.to_dict(orient="records")
  return render_template(
      "public_index.html",
      componentes=componentes,
      usuario=session.get("usuario"),
      error=request.args.get("error"),
  )


@app.route("/dashboard")
def dashboard():
  if "usuario" not in session or session["usuario"].get("tipo") != "interno":
    return redirect(url_for("index_publico"))
  return render_template("dashboard.html", usuario=session.get("usuario"))


# --- RUTAS DEL CRUD UNIFICADO ---
@app.route("/crud", methods=["GET"])
def crud_index():
  q = request.args.get("q", "").strip()
  edit_id = request.args.get("edit", type=int)
  products = _obtener_productos(q)

  selected = None
  if edit_id is not None:
    selected = _obtener_producto(edit_id)
  elif q and products:
    if q.isdigit():
      selected = next(
          (p for p in products if str(p.get("IDprod")) == q), products[0]
      )
    else:
      selected = products[0]

  return render_template(
      "Crud.html", products=products, q=q, selected=selected
  )


@app.route("/crud/create", methods=["POST"])
def crud_create():
  try:
    id_prod = int(request.form["IDprod"])
    nombre_prod = request.form["nombreProd"]
    costo_prod = float(request.form["costoprod"])
    existencias = int(request.form["existencias"])
    descripcion = request.form.get("descripcion", "")
  except (KeyError, ValueError) as e:
    return f"Error de formato en los campos: {e}", 400

  if _insertar_producto(
      id_prod, nombre_prod, costo_prod, existencias, descripcion
  ):
    return redirect(url_for("crud_index"))
  return "No se pudo guardar el producto (revisa conexión o ID duplicado)", 500


@app.route("/crud/update", methods=["POST"])
def crud_update():
  try:
    id_prod = int(request.form["IDprod"])
    nombre_prod = request.form["nombreProd"]
    costo_prod = float(request.form["costoprod"])
    existencias = int(request.form["existencias"])
    descripcion = request.form.get("descripcion", "")
  except (KeyError, ValueError) as e:
    return f"Error de formato en los campos: {e}", 400

  if _actualizar_producto(
      id_prod, nombre_prod, costo_prod, existencias, descripcion
  ):
    return redirect(url_for("crud_index"))
  return "No se pudo actualizar el producto", 500


@app.route("/crud/delete", methods=["POST"])
def crud_delete():
  try:
    id_prod = int(request.form["IDprod"])
  except (KeyError, ValueError) as e:
    return f"ID inválido para eliminar: {e}", 400

  if _eliminar_producto(id_prod):
    return redirect(url_for("crud_index"))
  return "No se encontró o no se pudo eliminar el producto", 404


# --- PÁGINAS DE SERVICIOS E INSTITUCIONALES ---
@app.route("/sobre-nosotros")
def sobre_nosotros():
  return render_template("sobre_nosotros.html")


@app.route("/contacto")
def contacto():
  return render_template("contacto.html")


@app.route("/seguridad")
def seguridad():
  return render_template("seguridad.html")


@app.route("/terminos")
def terminos():
  return render_template("terminos.html")


@app.route("/servicio/recepcion")
def servicio_recepcion():
  return render_template("servicio_recepcion.html")


@app.route("/servicio/diagnostico")
def servicio_diagnostico():
  return render_template("servicio_diagnostico.html")


@app.route("/servicio/inventario-qr")
def servicio_inventario():
  return render_template("servicio_inventario.html")

@app.route("/documentacion")
def documentacion():
  return render_template("documentacion.html")


@app.route("/manual-operativo")
def manual_operativo():
  return render_template("manual_operativo.html")


@app.route("/privacidad")
def privacidad():
  return render_template("privacidad.html")


@app.route("/empresas-it")
def empresas_it():
  return render_template("empresas_it.html")


@app.route("/soporte-avanzado")
def soporte_avanzado():
  return render_template("soporte_avanzado.html")


# --- ENDPOINTS API ---
@app.route("/api/inventario")
def api_inventario():
  df = obtener_inventario_analitico()
  return jsonify(df.to_dict(orient="records"))


@app.route("/api/procesar-salida", methods=["POST"])
def api_procesar_salida():
  data = request.get_json(silent=True) or {}
  items = data.get("items", [])
  if not items:
    return jsonify({"mensaje": "No hay productos en el carrito."}), 400

  conn = conectar_db()
  if conn is None:
    return jsonify({
        "mensaje": (
            "Salida simulada registrada (BD sin conexión). Cantidades de"
            f" ítems: {len(items)}."
        )
    })

  try:
    with conn.cursor() as cursor:
      for item in items:
        prod_id = int(item.get("id_producto") or item.get("IDprod"))
        cantidad = int(item.get("cantidad", 0))
        if cantidad <= 0:
          continue
        cursor.execute(
            "UPDATE productos SET existencias = existencias - %s WHERE IDprod ="
            " %s AND existencias >= %s",
            (cantidad, prod_id, cantidad),
        )
        if cursor.rowcount == 0:
          conn.rollback()
          return (
              jsonify({
                  "mensaje": (
                      f"Stock insuficiente o producto {prod_id} inexistente."
                  )
              }),
              400,
          )
    conn.commit()
    return jsonify({"mensaje": "Despacho procesado y stock actualizado en BD."})
  except Exception as e:
    conn.rollback()
    print(f"Error en /api/procesar-salida: {e}")
    return jsonify({"mensaje": "Error al procesar la salida en la BD."}), 500
  finally:
    conn.close()


@app.route("/api/registrar-admision", methods=["POST"])
def registrar_admision():
  datos = request.form
  cliente = datos.get("cliente")
  equipo = datos.get("equipo")
  serial = datos.get("serial")
  falla = datos.get("falla")

  return jsonify({
      "status": "success",
      "mensaje": (
          f"Equipo {equipo} (S/N: {serial}) registrado correctamente en el"
          f" sistema para el cliente {cliente}. Datos listos para persistencia"
          " SQL Server."
      ),
  })


if __name__ == "__main__":
  app.run(debug=True, port=5000)