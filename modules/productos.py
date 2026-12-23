
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_db

productos_bp = Blueprint("productos", __name__)


@productos_bp.route("/productos")
def listar():

    conn = get_db()

    productos = conn.execute("""
        SELECT
            p.*,
            c.nombre AS categoria
        FROM productos p
        INNER JOIN categorias c
            ON p.categoria_id = c.id
        WHERE p.activo = 1
        ORDER BY p.nombre
    """).fetchall()

    conn.close()

    return render_template(
        "productos.html",
        productos=productos
    )


@productos_bp.route("/productos/nuevo", methods=["GET", "POST"])
def nuevo():

    conn = get_db()

    categorias = conn.execute("""
        SELECT * FROM categorias
        WHERE activo = 1
        ORDER BY nombre
    """).fetchall()

    if request.method == "POST":

        categoria_id = request.form["categoria_id"]
        nombre = request.form["nombre"].strip()
        presentacion = request.form["presentacion"].strip()

        costo = float(request.form["costo"])
        precio = float(request.form["precio"])

        if not nombre or costo < 0 or precio < 0:
            flash("Verifica los datos del producto.", "error")
            conn.close()
            return redirect(url_for("productos.nuevo"))

        try:
            conn.execute("""
                INSERT INTO productos (
                    categoria_id,
                    nombre,
                    presentacion,
                    costo_unitario,
                    precio_venta
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                categoria_id,
                nombre,
                presentacion,
                costo,
                precio
            ))

            conn.commit()
            flash("Producto registrado correctamente.", "success")

        except Exception as e:
            conn.rollback()
            flash(f"Error al registrar: {e}", "error")

        finally:
            conn.close()

        return redirect(url_for("productos.listar"))

    conn.close()

    return render_template(
        "nuevo_producto.html",
        categorias=categorias
    )
