
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_PATH = os.path.join(
    BASE_DIR,
    "instance",
    "inventario.db"
)


def get_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    conn = get_db()
    cursor = conn.cursor()

    # Tabla de categorías
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            activo INTEGER DEFAULT 1
        )
    """)

    # Tabla de productos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoria_id INTEGER NOT NULL,
            nombre TEXT NOT NULL,
            presentacion TEXT,
            costo_unitario REAL NOT NULL DEFAULT 0,
            precio_venta REAL NOT NULL DEFAULT 0,
            existencia REAL NOT NULL DEFAULT 0,
            activo INTEGER DEFAULT 1,
            fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (categoria_id)
                REFERENCES categorias(id)
        )
    """)

    # Historial de movimientos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            cantidad REAL NOT NULL,
            costo_unitario REAL DEFAULT 0,
            motivo TEXT,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (producto_id)
                REFERENCES productos(id)
        )
    """)


    # Encabezado de compras
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proveedor TEXT,
            fecha DATE NOT NULL,
            observaciones TEXT,
            total REAL NOT NULL DEFAULT 0,
            fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Detalle de productos comprados
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detalle_compras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            compra_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            cantidad REAL NOT NULL,
            costo_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,

            FOREIGN KEY (compra_id) REFERENCES compras(id),
            FOREIGN KEY (producto_id) REFERENCES productos(id)
        )
    """)

        # Encabezado de conteos físicos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conteos_fisicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            motivo TEXT NOT NULL,
            total_productos INTEGER NOT NULL DEFAULT 0,
            total_ajustes INTEGER NOT NULL DEFAULT 0,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Detalle de cada conteo físico
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detalle_conteos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conteo_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            existencia_sistema REAL NOT NULL,
            cantidad_fisica REAL NOT NULL,
            diferencia REAL NOT NULL,
            costo_unitario REAL NOT NULL DEFAULT 0,

            FOREIGN KEY (conteo_id)
                REFERENCES conteos_fisicos(id),

            FOREIGN KEY (producto_id)
                REFERENCES productos(id)
        )
    """)

    # Categorías iniciales
    categorias = [
        "Cervezas",
        "Rones",
        "Whisky",
        "Vodka",
        "Ginebra",
        "Energizantes",
        "Refrescos",
        "Agua",
        "Otros"
    ]

    for categoria in categorias:
        cursor.execute("""
            INSERT OR IGNORE INTO categorias (nombre)
            VALUES (?)
        """, (categoria,))

    conn.commit()
    conn.close()
