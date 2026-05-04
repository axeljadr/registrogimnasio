from flask import Blueprint, render_template, request
from app.database import get_db

ganancias_bp = Blueprint('ganancias', __name__, url_prefix='/ganancias')

@ganancias_bp.route('/')
def index():
    db = get_db()
    fecha = request.args.get('fecha', '').strip()

    if fecha:
        pagos_dia = db.execute('''
            SELECT m.tipo, m.precio, m.fecha_pago, m.fecha_inicio, m.fecha_fin,
                   c.id AS cliente_id, c.nombre, c.apellido
            FROM membresias m
            JOIN clientes c ON c.id = m.cliente_id
            WHERE m.pagado = 1 AND m.fecha_pago = ?
            ORDER BY m.id DESC
        ''', (fecha,)).fetchall()
    else:
        pagos_dia = db.execute('''
            SELECT m.tipo, m.precio, m.fecha_pago, m.fecha_inicio, m.fecha_fin,
                   c.id AS cliente_id, c.nombre, c.apellido
            FROM membresias m
            JOIN clientes c ON c.id = m.cliente_id
            WHERE m.pagado = 1 AND m.fecha_pago = date('now')
            ORDER BY m.id DESC
        ''').fetchall()

    total_dia = sum(p['precio'] for p in pagos_dia)

    resumen = db.execute('''
        SELECT fecha_pago, COUNT(*) AS total_pagos, SUM(precio) AS total_dinero
        FROM membresias
        WHERE pagado = 1 AND fecha_pago IS NOT NULL
        GROUP BY fecha_pago
        ORDER BY fecha_pago DESC
    ''').fetchall()

    db.close()

    return render_template(
        'ganancias/index.html',
        pagos_dia=pagos_dia,
        total_dia=total_dia,
        resumen=resumen,
        fecha=fecha
    )