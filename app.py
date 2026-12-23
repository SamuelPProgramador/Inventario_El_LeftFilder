
from flask import Flask, render_template
from database import init_db, get_db
from modules.productos import productos_bp
from modules.inventario import inventario_bp
from modules.compras import compras_bp


app = Flask(__name__)
app.secret_key = "leftfielder-clave-local"

# Inicializar base de datos
init_db()

# Registrar módulos
app.register_blueprint(productos_bp)

app.register_blueprint(inventario_bp)

app.register_blueprint(compras_bp)

@app.route("/")
def dashboard():

    conn = get_db()

    resumen = conn.execute("""
        SELECT
            COUNT(*) AS total_productos,
            COALESCE(SUM(existencia), 0) AS total_unidades,
            COALESCE(SUM(existencia * costo_unitario), 0)
                AS valor_inventario,
            COALESCE(SUM(existencia * precio_venta), 0)
                AS valor_venta
        FROM productos
        WHERE activo = 1
    """).fetchone()

    conn.close()

    return render_template(
        "dashboard.html",
        resumen=resumen
    )



if __name__ == "__main__":
    app.run(debug=True)
