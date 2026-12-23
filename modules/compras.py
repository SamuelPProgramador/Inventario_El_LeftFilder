
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_db
from datetime import date

compras_bp = Blueprint("compras", __name__)


@compras_bp.route("/compras")
def listar():

    conn = get_db()

    compras = conn.execute("""
        SELECT
            c.*,
            COUNT(d.id) AS cantidad_productos
        FROM compras c
        LEFT JOIN detalle_compras d
            ON c.id = d.compra_id
        GROUP BY c.id
        ORDER BY c.fecha DESC, c.id DESC
    """).fetchall()

    conn.close()

    return render_template("compras.html", compras=compras)


@compras_bp.route("/compras/nueva", methods=["GET", "POST"])
def nueva():

    conn = get_db()

    productos = conn.execute("""
        SELECT id, nombre, presentacion, costo_unitario, existencia
        FROM productos
        WHERE activo = 1
        ORDER BY nombre, presentacion
    """).fetchall()

    if request.method == "POST":

        try:
            producto_id = int(request.form["producto_id"])
            cantidad = float(request.form["cantidad"])
            costo = float(request.form["costo"])
            proveedor = request.form.get("proveedor", "").strip()
            fecha_compra = request.form.get("fecha") or date.today().isoformat()
            observaciones = request.form.get("observaciones", "").strip()

            if cantidad <= 0 or costo < 0:
                raise ValueError("La cantidad debe ser mayor que cero y el costo no puede ser negativo.")

            if not date.fromisoformat(fecha_compra):
                raise ValueError("Fecha inválida.")

            conn.execute("BEGIN")

            producto = conn.execute("""
                SELECT id, existencia, costo_unitario
                FROM productos
                WHERE id = ? AND activo = 1
            """, (producto_id,)).fetchone()

            if not producto:
                raise ValueError("El producto seleccionado no existe.")

            existencia_anterior = producto["existencia"]
            costo_anterior = producto["costo_unitario"]

            nueva_existencia = existencia_anterior + cantidad

            if nueva_existencia > 0:
                nuevo_costo_promedio = (
                    (existencia_anterior * costo_anterior)
                    + (cantidad * costo)
                ) / nueva_existencia
            else:
                nuevo_costo_promedio = costo

            subtotal = cantidad * costo

            cursor = conn.execute("""
                INSERT INTO compras (
                    proveedor, fecha, observaciones, total
                )
                VALUES (?, ?, ?, ?)
            """, (
                proveedor,
                fecha_compra,
                observaciones,
                subtotal
            ))

            compra_id = cursor.lastrowid

            conn.execute("""
                INSERT INTO detalle_compras (
                    compra_id,
                    producto_id,
                    cantidad,
                    costo_unitario,
                    subtotal
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                compra_id,
                producto_id,
                cantidad,
                costo,
                subtotal
            ))

            conn.execute("""
                UPDATE productos
                SET existencia = ?,
                    costo_unitario = ?
                WHERE id = ?
            """, (
                nueva_existencia,
                nuevo_costo_promedio,
                producto_id
            ))

            conn.execute("""
                INSERT INTO movimientos (
                    producto_id,
                    tipo,
                    cantidad,
                    costo_unitario,
                    motivo
                )
                VALUES (?, 'COMPRA', ?, ?, ?)
            """, (
                producto_id,
                cantidad,
                costo,
                f"Compra #{compra_id}"
            ))

            conn.commit()

            flash("Compra registrada correctamente.", "success")

        except (ValueError, TypeError) as e:
            conn.rollback()
            flash(str(e), "error")

        except Exception:
            conn.rollback()
            flash("Error al registrar la compra. No se guardaron los cambios.", "error")

        finally:
            conn.close()

        return redirect(url_for("compras.listar"))

    conn.close()

    return render_template(
        "nueva_compra.html",
        productos=productos,
        fecha_actual=date.today().isoformat()
    )
