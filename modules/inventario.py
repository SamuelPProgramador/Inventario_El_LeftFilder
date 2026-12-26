from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)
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

                valor = request.form.get(
                    f"cantidad_{p['id']}", "0"
                )
                cantidad = float(valor or 0)

                if not math.isfinite(cantidad) or cantidad < 0:
                    raise ValueError(
                        "Las cantidades deben ser números positivos."
                    )

                if cantidad == 0:
                    continue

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
                        producto_id, tipo, cantidad,
                        costo_unitario, motivo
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
                f"Inventario inicial registrado. "
                f"Productos procesados: {registrados}.",
                "success"
            )

        except (ValueError, TypeError) as e:
            conn.rollback()
            flash(str(e), "error")

        except Exception:
            conn.rollback()
            flash(
                "Ocurrió un error al registrar el inventario.",
                "error"
            )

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


@inventario_bp.route(
    "/inventario/conteo",
    methods=["GET", "POST"]
)
def conteo_fisico():

    conn = get_db()

    if request.method == "POST":

        try:
            conn.execute("BEGIN IMMEDIATE")

            productos = conn.execute("""
                SELECT id, nombre, existencia, costo_unitario
                FROM productos
                WHERE activo = 1
                ORDER BY nombre
            """).fetchall()

            if not productos:
                raise ValueError(
                    "No hay productos activos para contar."
                )

            motivo = request.form.get(
                "motivo", ""
            ).strip()

            if not motivo:
                raise ValueError(
                    "Debes indicar el motivo del conteo."
                )

            conteo = []
            total_ajustes = 0

            # Validar todas las cantidades antes de actualizar
            for p in productos:

                valor = request.form.get(
                    f"fisico_{p['id']}"
                )

                if valor is None or valor.strip() == "":
                    raise ValueError(
                        f"Debes introducir la cantidad física "
                        f"de {p['nombre']}."
                    )

                cantidad_fisica = float(valor)

                if (
                    not math.isfinite(cantidad_fisica)
                    or cantidad_fisica < 0
                ):
                    raise ValueError(
                        f"La cantidad de {p['nombre']} "
                        "no es válida."
                    )

                existencia = float(p["existencia"])
                diferencia = cantidad_fisica - existencia

                if diferencia != 0:
                    total_ajustes += 1

                conteo.append({
                    "producto": p,
                    "cantidad_fisica": cantidad_fisica,
                    "existencia": existencia,
                    "diferencia": diferencia
                })

            # Crear encabezado del conteo
            cursor = conn.execute("""
                INSERT INTO conteos_fisicos (
                    motivo,
                    total_productos,
                    total_ajustes
                )
                VALUES (?, ?, ?)
            """, (
                motivo,
                len(conteo),
                total_ajustes
            ))

            conteo_id = cursor.lastrowid

            # Guardar detalle y registrar ajustes
            for item in conteo:

                p = item["producto"]
                diferencia = item["diferencia"]

                conn.execute("""
                    INSERT INTO detalle_conteos (
                        conteo_id,
                        producto_id,
                        existencia_sistema,
                        cantidad_fisica,
                        diferencia,
                        costo_unitario
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    conteo_id,
                    p["id"],
                    item["existencia"],
                    item["cantidad_fisica"],
                    diferencia,
                    p["costo_unitario"]
                ))

                if diferencia != 0:

                    conn.execute("""
                        UPDATE productos
                        SET existencia = ?
                        WHERE id = ?
                    """, (
                        item["cantidad_fisica"],
                        p["id"]
                    ))

                    conn.execute("""
                        INSERT INTO movimientos (
                            producto_id,
                            tipo,
                            cantidad,
                            costo_unitario,
                            motivo
                        )
                        VALUES (?, 'AJUSTE_CONTEO', ?, ?, ?)
                    """, (
                        p["id"],
                        diferencia,
                        p["costo_unitario"],
                        f"Conteo físico #{conteo_id}: {motivo}"
                    ))

            conn.commit()

            flash(
                f"Conteo físico #{conteo_id} registrado. "
                f"Productos revisados: {len(conteo)}. "
                f"Productos ajustados: {total_ajustes}.",
                "success"
            )

        except (ValueError, TypeError) as e:
            conn.rollback()
            flash(str(e), "error")

        except Exception:
            conn.rollback()
            flash(
                "Ocurrió un error al registrar el conteo físico.",
                "error"
            )

        finally:
            conn.close()

        return redirect(url_for("inventario.conteo_fisico"))

    productos = conn.execute("""
        SELECT
            p.id,
            p.nombre,
            p.presentacion,
            p.existencia,
            p.costo_unitario,
            c.nombre AS categoria
        FROM productos p
        INNER JOIN categorias c
            ON p.categoria_id = c.id
        WHERE p.activo = 1
        ORDER BY c.nombre, p.nombre, p.presentacion
    """).fetchall()

    conn.close()

    return render_template(
        "conteo_fisico.html",
        productos=productos
    )