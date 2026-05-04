from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.database import get_db
from app.utils import paginar as paginar_resultados
clientes_bp = Blueprint('clientes', __name__, url_prefix='/clientes')

from app.utils import paginar

@clientes_bp.route('/')
def lista():
    page = request.args.get('page', 1, type=int)
    db = get_db()
    todos = db.execute('SELECT * FROM clientes ORDER BY nombre').fetchall()
    db.close()
    paginado = paginar_resultados(todos, page, per_page=20)
    return render_template('clientes/lista.html', clientes=paginado)

@clientes_bp.route('/nuevo', methods=['GET', 'POST'])
def nuevo():
    if request.method == 'POST':
        nombre   = request.form['nombre'].strip()
        apellido = request.form['apellido'].strip()
        telefono = request.form.get('telefono', '').strip()
        email    = request.form.get('email', '').strip() or None
        fecha_nac = request.form.get('fecha_nac', '') or None

        if not nombre or not apellido:
            flash('Nombre y apellido son obligatorios', 'warning')
            return render_template('clientes/registrar.html')

        db = get_db()
        try:
            db.execute('''
                INSERT INTO clientes (nombre, apellido, telefono, email, fecha_nac)
                VALUES (?, ?, ?, ?, ?)
            ''', (nombre, apellido, telefono, email, fecha_nac))
            db.commit()
            flash(f'Cliente {nombre} {apellido} registrado ✅', 'success')
            return redirect(url_for('clientes.lista'))
        except Exception as e:
            flash(f'Error: {e}', 'danger')
        finally:
            db.close()

    return render_template('clientes/registrar.html')


@clientes_bp.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar(id):
    db = get_db()
    cliente = db.execute('SELECT * FROM clientes WHERE id = ?', (id,)).fetchone()

    if not cliente:
        flash('Cliente no encontrado', 'danger')
        return redirect(url_for('clientes.lista'))

    if request.method == 'POST':
        nombre    = request.form['nombre'].strip()
        apellido  = request.form['apellido'].strip()
        telefono  = request.form.get('telefono', '').strip()
        email     = request.form.get('email', '').strip() or None
        fecha_nac = request.form.get('fecha_nac', '') or None
        activo    = 1 if request.form.get('activo') else 0

        try:
            db.execute('''
                UPDATE clientes
                SET nombre=?, apellido=?, telefono=?, email=?, fecha_nac=?, activo=?
                WHERE id=?
            ''', (nombre, apellido, telefono, email, fecha_nac, activo, id))
            db.commit()
            flash('Cliente actualizado ✅', 'success')
            return redirect(url_for('clientes.detalle', id=id))
        except Exception as e:
            flash(f'Error: {e}', 'danger')
        finally:
            db.close()

    return render_template('clientes/editar.html', cliente=cliente)


@clientes_bp.route('/eliminar/<int:id>', methods=['POST'])
def eliminar(id):
    db = get_db()
    try:
        db.execute('DELETE FROM clientes WHERE id = ?', (id,))
        db.commit()
        flash('Cliente eliminado', 'info')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    finally:
        db.close()
    return redirect(url_for('clientes.lista'))


@clientes_bp.route('/<int:id>/asistencia', methods=['POST'])
def registrar_asistencia(id):
    db = get_db()
    try:
        db.execute('INSERT INTO asistencias (cliente_id) VALUES (?)', (id,))
        db.commit()
        flash('Asistencia registrada ✅', 'success')
    except Exception as e:
        flash(f'Error: {e}', 'danger')
    finally:
        db.close()
    return redirect(url_for('clientes.detalle', id=id))

# ─── DETALLE CLIENTE ───────────────────────────────────────────
@clientes_bp.route('/<int:id>')
def detalle(id):
    db = get_db()
    cliente = db.execute('SELECT * FROM clientes WHERE id = ?', (id,)).fetchone()

    if not cliente:
        flash('Cliente no encontrado', 'danger')
        return redirect(url_for('clientes.lista'))

    membresias = db.execute('''
        SELECT * FROM membresias WHERE cliente_id = ? ORDER BY fecha_inicio DESC
    ''', (id,)).fetchall()

    asistencias = db.execute('''
        SELECT * FROM asistencias WHERE cliente_id = ? 
        ORDER BY fecha DESC, hora DESC LIMIT 20
    ''', (id,)).fetchall()

    db.close()
    return render_template('clientes/detalle.html',
                           cliente=cliente,
                           membresias=membresias,
                           asistencias=asistencias)