import sqlite3

DATABASE = 'gimnasio.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON") 
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS clientes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre      TEXT    NOT NULL,
            apellido    TEXT    NOT NULL,
            telefono    TEXT,
            email       TEXT    UNIQUE,
            fecha_nac   TEXT,
            foto        TEXT,
            activo      INTEGER NOT NULL DEFAULT 1,
            fecha_reg   TEXT    NOT NULL DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS membresias (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id      INTEGER NOT NULL,
            tipo            TEXT    NOT NULL,
            precio          REAL    NOT NULL,
            fecha_inicio    TEXT    NOT NULL,
            fecha_fin       TEXT    NOT NULL,
            pagado          INTEGER NOT NULL DEFAULT 0,
            fecha_pago      TEXT,
            notas           TEXT,
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        );

        CREATE TABLE IF NOT EXISTS asistencias (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id  INTEGER NOT NULL,
            fecha       TEXT    NOT NULL DEFAULT (date('now')),
            hora        TEXT    NOT NULL DEFAULT (time('now')),
            FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        );
    ''')
    conn.commit()
    conn.close()
    print("✅ Base de datos inicializada correctamente")

if __name__ == '__main__':
    init_db()