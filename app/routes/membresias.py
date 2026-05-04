from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.database import get_db
from datetime import datetime, timedelta

membresias_bp = Blueprint('membresias', __name__, url_prefix='/membresias')

DURACIONES = {
    'mensual':    30,
    'quincenal':  15,
    'semanal':     7,
    'anual':      365
}

@membresias_bp.route('/nueva/<int:cliente_id>', methods=['GET', 'POST'])
def nueva(cliente_id):
    db = get_db()
    cliente = db.execute('SELECT * FROM clientes WHERE id = ?', (cliente_id,)).fetchone()

    if not cliente:
        flash('Cliente no encontrado', 'danger')
        return redirect(url_for('clientes.lista'))

    if request.method == 'POST':
        tipo      = request.form['tipo']
        precio    = request.form['precio']
        pagado    = 1 if request.form.get('pagado') else 0
        fecha_inicio = request.form.get('fecha_inicio') or datetime.today().strftime('%Y-%m-%d')
        dias      = DURACIONES.get(tipo, 30)
        fecha_fin = (datetime.today() + timedelta(days=dias)).strftime('%Y-%m-%d')
        notas     = request.form.get('notas', '').strip()
        fecha_pago = request.form.get('fecha_pago') or datetime.today().strftime('%Y-%m-%d')
        try:
            db.execute('''
                INSERT INTO membresias (cliente_id, tipo, precio, fecha_inicio, fecha_fin, pagado, fecha_pago, notas)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (cliente_id, tipo, precio, fecha_inicio, fecha_fin, pagado, fecha_pago, notas))
            db.commit()
            flash(f'Membresía {tipo} registrada', 'success')
            return redirect(url_for('clientes.detalle', id=cliente_id))
        except Exception as e:
            flash(f'Error: {e}', 'danger')
        finally:
            db.close()

    return render_template('membresias/nueva.html', cliente=cliente)


@membresias_bp.route('/pagar/<int:id>', methods=['POST'])
def pagar(id):
    db = get_db()
    try:
        membresia = db.execute('SELECT * FROM membresias WHERE id = ?', (id,)).fetchone()
        db.execute('''
            UPDATE membresias SET pagado = 1, fecha_pago = ? WHERE id = ?
        ''', (datetime.today().strftime('%Y-%m-%d'), id))
        db.commit()
        flash('Membresía marcada como pagada', 'success')
        return redirect(url_for('clientes.detalle', id=membresia['cliente_id']))
    except Exception as e:
        flash(f'Error: {e}', 'danger')
        return redirect(url_for('clientes.lista'))
    finally:
        db.close()


@membresias_bp.route('/renovar/<int:id>', methods=['POST'])
def renovar(id):
    db = get_db()
    try:
        m = db.execute('SELECT * FROM membresias WHERE id = ?', (id,)).fetchone()
        dias = DURACIONES.get(m['tipo'], 30)
        nueva_inicio = datetime.today().strftime('%Y-%m-%d')
        nueva_fin    = (datetime.today() + timedelta(days=dias)).strftime('%Y-%m-%d')

        db.execute('''
            INSERT INTO membresias (cliente_id, tipo, precio, fecha_inicio, fecha_fin, pagado, fecha_pago)
            VALUES (?, ?, ?, ?, ?, 0, NULL)
        ''', (m['cliente_id'], m['tipo'], m['precio'], nueva_inicio, nueva_fin))
        db.commit()
        flash(f'Membresía renovada hasta {nueva_fin}', 'success')
        return redirect(url_for('clientes.detalle', id=m['cliente_id']))
    except Exception as e:
        flash(f'Error: {e}', 'danger')
        return redirect(url_for('clientes.lista'))
    finally:
        db.close()


@membresias_bp.route('/eliminar/<int:id>', methods=['POST'])
def eliminar(id):
    db = get_db()
    try:
        m = db.execute('SELECT * FROM membresias WHERE id = ?', (id,)).fetchone()
        cliente_id = m['cliente_id']
        db.execute('DELETE FROM membresias WHERE id = ?', (id,))
        db.commit()
        flash('Membresía eliminada', 'info')
        return redirect(url_for('clientes.detalle', id=cliente_id))
    except Exception as e:
        flash(f'Error: {e}', 'danger')
        return redirect(url_for('clientes.lista'))
    finally:
        db.close()

@membresias_bp.route('/')
def lista():
    db = get_db()
    busqueda = request.args.get('q', '')

    if busqueda:
        membresias = db.execute('''
            SELECT m.*, c.nombre, c.apellido, c.telefono
            FROM membresias m
            JOIN clientes c ON c.id = m.cliente_id
            WHERE c.nombre LIKE ? OR c.apellido LIKE ? OR c.telefono LIKE ?
            ORDER BY m.fecha_fin DESC
        ''', (f'%{busqueda}%', f'%{busqueda}%', f'%{busqueda}%')).fetchall()
    else:
        membresias = db.execute('''
            SELECT m.*, c.nombre, c.apellido, c.telefono
            FROM membresias m
            JOIN clientes c ON c.id = m.cliente_id
            ORDER BY m.fecha_fin DESC
        ''').fetchall()

    db.close()
    return render_template('membresias/lista.html', membresias=membresias, busqueda=busqueda)


@membresias_bp.route('/nueva', methods=['GET', 'POST'])
def nueva_general():
    db = get_db()
    busqueda = request.args.get('q', '')
    clientes = []

    if busqueda:
        clientes = db.execute('''
            SELECT * FROM clientes
            WHERE nombre LIKE ? OR apellido LIKE ? OR id = ?
            ORDER BY nombre
        ''', (f'%{busqueda}%', f'%{busqueda}%', busqueda if busqueda.isdigit() else -1)).fetchall()

    db.close()
    return render_template('membresias/buscar_cliente.html', clientes=clientes, busqueda=busqueda)