from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
import sqlite3
from datetime import datetime, timedelta
from dotenv import load_dotenv
import calendar
from waitress import serve
from dotenv import load_dotenv
load_dotenv()  # Carga las variables de entorno desde .env

app = Flask(__name__)

app.secret_key = 'dev-key-solo-para-pruebas'

DATABASE = 'gimnasio.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Para acceder a las columnas por nombre
    return conn

get_db_connection()
#adaptar el dispositvo para que sirva de servidor yn optener una ip para nombrar el puerto 
@app.route('/')
def HOME():
    return redirect(url_for('home'))


@app.route('/home', methods=['GET'])
def home():
    return render_template('home.html')


@app.route('/mostrar_clientes')
def mostrar_clientes():
    try:
        conn = get_db_connection()
        clientes = conn.execute('SELECT id, nombre, edad, tipo_cliente, fecha_registro FROM clientes ORDER BY id desc').fetchall()
        conn.close()
        
        if not clientes:
            return render_template('clientes.html', clientes=[], mensaje="No hay clientes registrados")
            
        return render_template('clientes.html', clientes=clientes)
    except Exception as e:
        return f"Error al acceder a la base de datos: {str(e)}", 500


@app.route('/new_client', methods=['GET', 'POST'])
def new_client():
    if request.method == 'POST':
        monto = int(request.form['amount'])
        nombre = request.form['name']
        tipo_suscripcion = request.form['subscriptionType']
        edad = int(request.form["age"])
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
        INSERT INTO clientes (nombre, monto, edad, tipo_cliente)
        VALUES (?, ?, ?, ?)
        ''', (nombre,monto, edad, tipo_suscripcion))
        
        cliente_id = cursor.lastrowid
        
        # Obtener datos del cliente recién registrado
        cursor.execute('SELECT id, nombre, edad, tipo_cliente, fecha_registro FROM clientes WHERE id = ?', (cliente_id,))
        cliente = cursor.fetchone()
    
        conn.commit()
        conn.close()
        
        return render_template('confirmacion.html', cliente=cliente)
    return render_template('new_client.html') 


@app.route('/buscar_cliente', methods=['GET', 'POST'])
def buscar_cliente():
    conn = get_db_connection()
    
    if request.method == 'POST':
        busqueda = request.form['busqueda']

        if not busqueda:
            flash('Debe ingresar un término de búsqueda', 'warning')
    
        clientes = conn.execute('''
            SELECT * FROM clientes 
            WHERE id = ? OR nombre LIKE ?
            ORDER BY nombre
        ''', (busqueda if busqueda.isdigit() else -1, 
              f'%{busqueda}%')).fetchall()
        
        if not clientes:
            flash("Cliente no encontrado", 'danger')

        conn.close()
        return render_template('buscar_cliente.html', clientes=clientes, busqueda=busqueda)

    conn.close()
    return render_template('buscar_cliente.html')

# Perfil del cliente
@app.route('/cliente/<int:cliente_id>')
def perfil_cliente(cliente_id):
    conn = get_db_connection()
    
    # Datos básicos del cliente
    cliente = conn.execute('SELECT * FROM clientes WHERE id = ?', (cliente_id,)).fetchone()

    # Historial de mensualidades
    mensualidades = conn.execute('''
        SELECT *, 
               CAST(julianday(fecha_fin) - julianday('now') AS INTEGER) AS dias_restantes
        FROM mensualidades 
        WHERE cliente_id = ?
        ORDER BY fecha_inicio DESC
        limit 12
    ''', (cliente_id,)).fetchall()
    
    # Historial de asistencias
    asistencias = conn.execute('''
        SELECT * FROM asistencias 
        WHERE cliente_id = ?
        ORDER BY fecha DESC, hora DESC
        limit 15
    ''', (cliente_id,)).fetchall()
    
    conn.close()
    
    return render_template('review_Client.html', 
                         cliente=cliente,
                         mensualidades=mensualidades,
                         asistencias=asistencias)


@app.route('/mostrar_mensualidades')
def mostrar_mensualidades():
    conn = get_db_connection()
    mensualidades = conn.execute('''
        SELECT 
            m.id,
            c.nombre,
            m.fecha_inicio,
            m.fecha_fin,
            m.monto,
            CAST(julianday(m.fecha_fin) - julianday('now') AS INTEGER) AS dias_restantes
        FROM mensualidades m
        JOIN clientes c ON m.cliente_id = c.id
        ORDER BY m.fecha_inicio DESC
    ''').fetchall()
    
    conn.close()
    return render_template('mensualidades.html', mensualidades=mensualidades)
    


    
@app.route('/nueva_mensualidad', methods=['GET'])
def mostrar_formulario():
    return render_template('new_mensualidades.html')

# Procesar formulario (POST)
@app.route('/nueva_mensualidad', methods=['GET', 'POST'])
def nueva_mensualidad():
    if request.method == 'POST':
        # Obtener datos del formulario
        cliente_id = request.form['clienteid']
        tipo = request.form['subscriptionType']
        monto = int(request.form['amount'])
        fecha_inicio = request.form['paymentDate']
        expiration_date = request.form.get('expirationDate')

        conn = sqlite3.connect('gimnasio.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO mensualidades (cliente_id, tipo_memebresia, monto, fecha_inicio, fecha_fin)
            VALUES (?, ?, ?, ?, ?)
        ''', (cliente_id, tipo, monto, fecha_inicio, expiration_date))
        
        pago_id = cursor.lastrowid
        
        conn.commit()
        
        # Obtener datos del cliente para la confirmación
        cliente = conn.execute('SELECT nombre FROM clientes WHERE id = ?', (cliente_id,)).fetchone()

        conn.close()

        return redirect(url_for('confirmacion_pago', 
                             pago_id=pago_id,
                             cliente_nombre=cliente[0],
                             tipo=tipo,
                             monto=monto,
                             fecha_fin=expiration_date))
    

@app.route('/confirmacion_pago', methods=['GET'])
def confirmacion_pago():
    return render_template('confirmacion_pago.html',
                         pago_id=request.args.get('pago_id'),
                         cliente_nombre=request.args.get('cliente_nombre'),
                         tipo=request.args.get('tipo'),
                         monto=request.args.get('monto'),
                         fecha_fin=request.args.get('fecha_fin'))

@app.route('/get_client_info', methods=['GET'])
def verificar_cliente():
    client_id = request.args.get('id')
    conn = get_db_connection()
    cliente = conn.execute('SELECT nombre FROM clientes WHERE id = ?', (client_id,)).fetchone()
    conn.close()
    
    if cliente:
        return jsonify({
            'success': True,
            'nombre': cliente['nombre']
        })
    return jsonify({'success': False})

@app.route('/asistencias')
def asistencias():
    conn = get_db_connection()

    asistencias = conn.execute('''
        SELECT 
            a.id,
            a.hora,
            a.cliente_id,
            c.nombre,
            m.fecha_fin,
            CASE 
                WHEN date(m.fecha_fin) >= date('now', '+7 days') THEN 'success'
                WHEN date(m.fecha_fin) >= date('now') THEN 'warning'
                ELSE 'danger'
            END as estado_membresia,
            julianday(m.fecha_fin) - julianday('now') as dias_restantes
        FROM asistencias a
        JOIN clientes c ON a.cliente_id = c.id
        JOIN mensualidades m ON c.id = m.cliente_id
        WHERE a.fecha = DATE('now')
        ORDER BY a.hora DESC
    ''').fetchall()
    
    fecha_actual = datetime.now().strftime('%d/%m/%Y')
    hora_actual = datetime.now().strftime("%H:%M:%S")
    conn.close()
    
    return render_template('asistencias.html', 
                         asistencias=asistencias,
                         fecha_actual=fecha_actual,
                         hora_actual=hora_actual)


@app.route('/registrar_asistencia_review', methods=['POST'])
def registrar_asistencia_review():
    try:
        cliente_id = request.form['cliente_id']
        hora=datetime.now().strftime("%H:%M:%S")
        conn = get_db_connection()
        conn.execute('INSERT INTO asistencias (cliente_id,hora) VALUES (?,?)', (cliente_id,hora))
        conn.commit()
        conn.close()
        
        flash('Asistencia registrada exitosamente', 'success')
        return redirect(url_for('perfil_cliente', cliente_id=cliente_id))
    
    except KeyError:
        flash('Error: Falta el ID del cliente', 'danger')
        return redirect(url_for('buscar_cliente'))
    
    except Exception as e:
        flash(f'Error al registrar asistencia: {str(e)}', 'danger')
        return redirect(url_for('perfil_cliente', cliente_id=cliente_id))
    
@app.route('/registrar_asistencia', methods=['POST'])
def registrar_asistencia():
    try:
        cliente_id = request.form['cliente_id']
        hora=datetime.now().strftime("%H:%M:%S")
        conn = get_db_connection()
        conn.execute('INSERT INTO asistencias (cliente_id,hora) VALUES (?,?)', (cliente_id,hora))
        conn.commit()
        conn.close()
        
        flash('Asistencia registrada exitosamente', 'success')
        return redirect(url_for('asistencias', cliente_id=cliente_id))
    
    except KeyError:
        flash('Error: Falta el ID del cliente', 'danger')
        return redirect(url_for('asistencias'))
    
    except Exception as e:
        flash(f'Error al registrar asistencia: {str(e)}', 'danger')
        return redirect(url_for('asistencias', cliente_id=cliente_id))
    
@app.route('/ganancias')
def ver_ganancias():
    conn = get_db_connection()
    
    # Ganancias por registros
    registros = conn.execute('''
        SELECT fecha_registro, COUNT(*) as cantidad, SUM(monto) as total_dia
        FROM clientes
        GROUP BY fecha_registro
        ORDER BY fecha_registro DESC
    ''').fetchall()
    
    # Ganancias por mensualidades
    mensualidades = conn.execute('''
        SELECT fecha_registro, COUNT(*) as cantidad, SUM(monto) as total_dia
        FROM mensualidades
        GROUP BY fecha_registro
        ORDER BY fecha_registro DESC
    ''').fetchall()
    
    # Totales generales
    total_registros = conn.execute('SELECT SUM(monto) FROM clientes').fetchone()[0] or 0
    total_mensualidades = conn.execute('SELECT SUM(monto) FROM mensualidades').fetchone()[0] or 0
    ganancia_total = total_registros + total_mensualidades
    
    conn.close()
    
    return render_template('Ganancias_Dia.html',
                         registros=registros,
                         mensualidades=mensualidades,
                         total_registros=total_registros,
                         total_mensualidades=total_mensualidades,
                         ganancia_total=ganancia_total)



if __name__ == "__main__":
    serve(app, host="127.0.0.1", port=5000)