from flask import Blueprint, render_template, request, jsonify
from app.database import get_db
from datetime import datetime

asistencias_bp = Blueprint('asistencias', __name__, url_prefix='/asistencias')


def obtener_cliente_con_membresia(db, condicion_sql, params):
    query = f'''
        SELECT
            c.id,
            c.nombre,
            c.apellido,
            c.telefono,
            c.activo,
            m.fecha_fin,
            CASE
                WHEN m.fecha_fin IS NULL THEN NULL
                ELSE CAST(julianday(m.fecha_fin) - julianday(date('now')) AS INTEGER)
            END AS dias_restantes
        FROM clientes c
        LEFT JOIN membresias m ON m.id = (
            SELECT id
            FROM membresias
            WHERE cliente_id = c.id
            ORDER BY fecha_fin DESC, id DESC
            LIMIT 1
        )
        WHERE {condicion_sql}
        LIMIT 1
    '''
    return db.execute(query, params).fetchone()


@asistencias_bp.route('/')
def lista():
    db = get_db()

    asistencias_hoy = db.execute('''
        SELECT
            a.id,
            a.cliente_id,
            a.fecha,
            a.hora,
            c.nombre,
            c.apellido,
            m.fecha_fin,
            CASE
                WHEN m.fecha_fin IS NULL THEN NULL
                ELSE CAST(julianday(m.fecha_fin) - julianday(date('now')) AS INTEGER)
            END AS dias_restantes
        FROM asistencias a
        JOIN clientes c ON c.id = a.cliente_id
        LEFT JOIN membresias m ON m.id = (
            SELECT id
            FROM membresias
            WHERE cliente_id = c.id
            ORDER BY fecha_fin DESC, id DESC
            LIMIT 1
        )
        WHERE a.fecha = date('now')
        ORDER BY a.hora DESC, a.id DESC
    ''').fetchall()

    total_hoy = len(asistencias_hoy)
    today = datetime.today().strftime('%Y-%m-%d')

    db.close()
    return render_template(
        'asistencias/lista.html',
        asistencias_hoy=asistencias_hoy,
        total_hoy=total_hoy,
        today=today
    )


@asistencias_bp.route('/buscar')
def buscar():
    q = request.args.get('q', '').strip()
    db = get_db()

    if not q:
        db.close()
        return jsonify({'ok': False, 'mensaje': 'Escribe un ID o nombre'})

    if q.isdigit():
        cliente = obtener_cliente_con_membresia(db, 'c.id = ?', (q,))
    else:
        cliente = obtener_cliente_con_membresia(
            db,
            '(c.nombre LIKE ? OR c.apellido LIKE ?)',
            (f'%{q}%', f'%{q}%')
        )

    if not cliente:
        db.close()
        return jsonify({'ok': False, 'mensaje': 'Cliente no encontrado'})

    ya_registro = db.execute('''
        SELECT id
        FROM asistencias
        WHERE cliente_id = ? AND fecha = date('now')
    ''', (cliente['id'],)).fetchone()

    db.close()

    return jsonify({
        'ok': True,
        'ya_registro': bool(ya_registro),
        'cliente': {
            'id': cliente['id'],
            'nombre': cliente['nombre'],
            'apellido': cliente['apellido'] or '',
            'telefono': cliente['telefono'] or '',
            'fecha_fin': cliente['fecha_fin'],
            'dias_restantes': cliente['dias_restantes'],
            'activo': cliente['activo']
        }
    })


@asistencias_bp.route('/registrar', methods=['POST'])
def registrar():
    data = request.get_json()
    cliente_id = str(data.get('cliente_id', '')).strip()

    db = get_db()

    if not cliente_id.isdigit():
        db.close()
        return jsonify({'ok': False, 'mensaje': 'ID inválido'})

    cliente = db.execute('SELECT id, nombre, apellido FROM clientes WHERE id = ?', (cliente_id,)).fetchone()
    if not cliente:
        db.close()
        return jsonify({'ok': False, 'mensaje': 'Cliente no encontrado'})

    ya_registro = db.execute('''
        SELECT id
        FROM asistencias
        WHERE cliente_id = ? AND fecha = date('now')
    ''', (cliente_id,)).fetchone()

    if ya_registro:
        db.close()
        return jsonify({'ok': False, 'mensaje': 'Este cliente ya registró asistencia hoy'})

    db.execute('INSERT INTO asistencias (cliente_id) VALUES (?)', (cliente_id,))
    db.commit()

    fila = db.execute('''
        SELECT
            a.id,
            a.cliente_id,
            a.hora,
            c.nombre,
            c.apellido,
            m.fecha_fin,
            CASE
                WHEN m.fecha_fin IS NULL THEN NULL
                ELSE CAST(julianday(m.fecha_fin) - julianday(date('now')) AS INTEGER)
            END AS dias_restantes
        FROM asistencias a
        JOIN clientes c ON c.id = a.cliente_id
        LEFT JOIN membresias m ON m.id = (
            SELECT id
            FROM membresias
            WHERE cliente_id = c.id
            ORDER BY fecha_fin DESC, id DESC
            LIMIT 1
        )
        WHERE a.id = last_insert_rowid()
    ''').fetchone()

    db.close()

    return jsonify({
        'ok': True,
        'registro': {
            'cliente_id': fila['cliente_id'],
            'nombre': fila['nombre'],
            'apellido': fila['apellido'] or '',
            'hora': fila['hora'][:5],
            'fecha_fin': fila['fecha_fin'],
            'dias_restantes': fila['dias_restantes']
        }
    })


@asistencias_bp.route('/registro-rapido', methods=['POST'])
def registro_rapido():
    data = request.get_json()
    nombre = (data.get('nombre') or '').strip()

    if not nombre:
        return jsonify({'ok': False, 'mensaje': 'Escribe el nombre del cliente temporal'})

    hoy = datetime.today().strftime('%Y-%m-%d')
    db = get_db()

    cursor = db.execute('''
        INSERT INTO clientes (nombre, apellido, activo, fecha_reg)
        VALUES (?, ?, 1, ?)
    ''', (nombre, '', hoy))
    cliente_id = cursor.lastrowid

    db.execute('''
        INSERT INTO membresias (cliente_id, tipo, precio, fecha_inicio, fecha_fin, pagado, fecha_pago, notas)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (cliente_id, 'temporal', 0, hoy, hoy, 1, hoy, 'Registro rápido por un día'))

    db.execute('INSERT INTO asistencias (cliente_id) VALUES (?)', (cliente_id,))
    db.commit()

    fila = db.execute('''
        SELECT
            a.cliente_id,
            a.hora,
            c.nombre,
            c.apellido,
            m.fecha_fin,
            CASE
                WHEN m.fecha_fin IS NULL THEN NULL
                ELSE CAST(julianday(m.fecha_fin) - julianday(date('now')) AS INTEGER)
            END AS dias_restantes
        FROM asistencias a
        JOIN clientes c ON c.id = a.cliente_id
        LEFT JOIN membresias m ON m.id = (
            SELECT id
            FROM membresias
            WHERE cliente_id = c.id
            ORDER BY fecha_fin DESC, id DESC
            LIMIT 1
        )
        WHERE a.id = last_insert_rowid()
    ''').fetchone()

    db.close()

    return jsonify({
        'ok': True,
        'registro': {
            'cliente_id': fila['cliente_id'],
            'nombre': fila['nombre'],
            'apellido': fila['apellido'] or '',
            'hora': fila['hora'][:5],
            'fecha_fin': fila['fecha_fin'],
            'dias_restantes': fila['dias_restantes']
        }
    })

# ─── HISTORIAL COMPLETO ────────────────────────────────────────
@asistencias_bp.route('/historial')
def historial():
    db = get_db()
    busqueda = request.args.get('q', '')
    fecha    = request.args.get('fecha', '')

    query = '''
        SELECT a.*, c.nombre, c.apellido
        FROM asistencias a
        JOIN clientes c ON c.id = a.cliente_id
        WHERE 1=1
    '''
    params = []

    if busqueda:
        query += ' AND (c.nombre LIKE ? OR c.apellido LIKE ?)'
        params += [f'%{busqueda}%', f'%{busqueda}%']

    if fecha:
        query += ' AND a.fecha = ?'
        params.append(fecha)

    query += ' ORDER BY a.fecha DESC, a.hora DESC'

    asistencias = db.execute(query, params).fetchall()
    db.close()
    return render_template('asistencias/historial.html',
                           asistencias=asistencias,
                           busqueda=busqueda,
                           fecha=fecha)