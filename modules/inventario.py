
from flask import Blueprint, render_template, request, redirect, url_for, flash
from database import get_db
import math

inventario_bp = Blueprint("inventario", __name__)


@inventario_bp.route("/inventario/inicial", methods=["GET", "POST"])
def inicial():

    conn = get_db()

    if request.method == "POST":

        try:
            conn.execute("BEGIN")

            productos = conn.execute("""
                SELECT id, nombre, presentacion,
                       costo_unitario, existencia
                FROM productos
                WHERE activo = 1
            """).fetchall()

            registrados = 0

            for p in productos:

                valor = request.form.get(f"cantidad_{p['id']}", "0")
                cantidad = float(valor or 0)

                if not math.isfinite(cantidad) or cantidad < 0:
                    raise ValueError("Las cantidades deben ser números positivos.")

                if cantidad == 0:
                    continue

                # Evitar registrar dos veces la apertura
                existe = conn.execute("""
                    SELECT id
                    FROM movimientos
                    WHERE producto_id = ?
                      AND tipo = 'INVENTARIO_INICIAL'
                """, (p["id"],)).fetchone()

                if existe:
                    raise ValueError(
                        f"{p['nombre']} ya tiene un inventario inicial."
                    )

                if p["existencia"] != 0:
                    raise ValueError(
                        f"{p['nombre']} ya tiene existencias registradas."
                    )

                conn.execute("""
                    UPDATE productos
                    SET existencia = ?
                    WHERE id = ?
                """, (cantidad, p["id"]))

                conn.execute("""
                    INSERT INTO movimientos (
                        producto_id,
                        tipo,
                        cantidad,
                        costo_unitario,
                        motivo
                    )
                    VALUES (?, 'INVENTARIO_INICIAL', ?, ?, ?)
                """, (
                    p["id"],
                    cantidad,
                    p["costo_unitario"],
                    "Apertura inicial del negocio"
                ))

                registrados += 1

            conn.commit()

            flash(
                f"Inventario inicial registrado. Productos procesados: {registrados}.",
                "success"
            )

        except (ValueError, TypeError) as e:
            conn.rollback()
            flash(str(e), "error")

        except Exception:
            conn.rollback()
            flash("Ocurrió un error al registrar el inventario.", "error")

        finally:
            conn.close()

        return redirect(url_for("inventario.inicial"))

    productos = conn.execute("""
        SELECT
            p.*,
            c.nombre AS categoria,
            EXISTS (
                SELECT 1
                FROM movimientos m
                WHERE m.producto_id = p.id
                  AND m.tipo = 'INVENTARIO_INICIAL'
            ) AS inventario_registrado
        FROM productos p
        INNER JOIN categorias c
            ON p.categoria_id = c.id
        WHERE p.activo = 1
        ORDER BY c.nombre, p.nombre, p.presentacion
    """).fetchall()

    conn.close()

    return render_template(
        "inventario_inicial.html",
        productos=productos
    )
