# app.py
from flask import Flask, request, render_template_string, redirect, url_for, send_file, flash
from datetime import datetime, timedelta
import sqlite3
import os
import pandas as pd

app = Flask(__name__)
app.secret_key = 'clave_segura'
DB_NAME = 'visitas.db'

# Inicializar base de datos
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS visitas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombres TEXT NOT NULL,
                apellidos TEXT NOT NULL,
                telefono TEXT NOT NULL,
                direccion TEXT NOT NULL,
                fecha_mantenimiento TEXT NOT NULL,
                meses INTEGER NOT NULL,
                tipo TEXT NOT NULL,
                tipo_equipo TEXT NOT NULL,
                cantidad INTEGER NOT NULL,
                observaciones TEXT,
                fotos TEXT
            )
        ''')
        conn.commit()

init_db()

# Calcular estado
def calcular_estado(fecha_mantenimiento, meses):
    fecha_mantenimiento = datetime.strptime(fecha_mantenimiento, '%Y-%m-%d')
    proxima_visita = fecha_mantenimiento + timedelta(days=meses * 30)
    dias_restantes = (proxima_visita - datetime.now()).days

    if dias_restantes < -15:
        return 'Vencido'
    elif dias_restantes < 0:
        return 'Atrasado'
    else:
        return 'Próximo'

# Página principal
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        data = request.form

        # Validaciones obligatorias
        campos_obligatorios = ['nombres', 'apellidos', 'telefono', 'direccion', 'tipo']
        for campo in campos_obligatorios:
            if not data.get(campo):
                flash(f'⚠️ El campo "{campo.capitalize()}" es obligatorio.', 'error')
                return redirect(url_for('index'))

        # Fecha por defecto = hoy
        fecha_mantenimiento = data.get('fecha_mantenimiento')
        if not fecha_mantenimiento:
            fecha_mantenimiento = datetime.now().strftime('%Y-%m-%d')

        # Validar meses
        try:
            meses = int(data.get('meses', 1))
            if meses <= 0:
                meses = 1
        except ValueError:
            meses = 1

        # Validar cantidad
        try:
            cantidad = int(data.get('cantidad', 1))
            if cantidad <= 0:
                cantidad = 1
        except ValueError:
            cantidad = 1

        # Fotos
        fotos = []
        os.makedirs('static', exist_ok=True)
        for f in request.files.getlist('fotos'):
            if f.filename:
                ruta = os.path.join('static', f.filename)
                f.save(ruta)
                fotos.append(f.filename)
        fotos_guardadas = ','.join(fotos)

        # Convertir texto a mayúsculas
        nombres = data['nombres'].upper()
        apellidos = data['apellidos'].upper()
        telefono = data['telefono']
        direccion = data['direccion'].upper()
        tipo = data['tipo'].upper()
        tipo_equipo = data.get('tipo_equipo', 'AIRE ACONDICIONADO').upper()
        observaciones = data.get('observaciones', '').upper()

        # Guardar en la BD
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO visitas (nombres, apellidos, telefono, direccion, fecha_mantenimiento, meses, tipo, tipo_equipo, cantidad, observaciones, fotos)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                nombres, apellidos, telefono, direccion,
                fecha_mantenimiento, meses, tipo, tipo_equipo, cantidad,
                observaciones, fotos_guardadas
            ))
            conn.commit()

        flash('✅ Registro guardado correctamente.', 'success')
        return redirect(url_for('index'))

    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Registro de Mantenimientos</title>
            <meta charset="utf-8">
            <script>
                function toggleCantidad() {
                    const tipo = document.getElementById("tipo").value;
                    const cantidadDiv = document.getElementById("divCantidad");
                    if (tipo === "Preventivo" || tipo === "Instalación") {
                        cantidadDiv.style.display = "block";
                    } else {
                        cantidadDiv.style.display = "none";
                    }
                }
            </script>
        </head>
        <body style="font-family: Arial; margin: 40px;">
            <h2>📋 Registro de Mantenimiento de Equipos</h2>
            
            {% with messages = get_flashed_messages(with_categories=true) %}
              {% if messages %}
                <ul>
                  {% for category, message in messages %}
                    <li style="color: {% if category == 'error' %}red{% else %}green{% endif %};">{{ message }}</li>
                  {% endfor %}
                </ul>
              {% endif %}
            {% endwith %}
            
            <form method="POST" enctype="multipart/form-data">
                <label>Nombres:</label><br>
                <input type="text" name="nombres" required><br><br>

                <label>Apellidos:</label><br>
                <input type="text" name="apellidos" required><br><br>

                <label>Teléfono:</label><br>
                <input type="text" name="telefono" required><br><br>

                <label>Dirección:</label><br>
                <input type="text" name="direccion" required><br><br>

                <label>Fecha Mantenimiento:</label><br>
                <input type="date" name="fecha_mantenimiento" value="{{ datetime.utcnow().strftime('%Y-%m-%d') }}"><br><br>

                <label>Meses hasta próximo mantenimiento:</label><br>
                <input type="number" name="meses" min="1" value="1"><br><br>

                <label>Tipo de mantenimiento:</label><br>
                <select name="tipo" id="tipo" onchange="toggleCantidad()" required>
                    <option value="">Seleccione...</option>
                    <option>Preventivo</option>
                    <option>Correctivo</option>
                    <option>Instalación</option>
                </select><br><br>

                <label>Tipo de equipo:</label><br>
                <select name="tipo_equipo">
                    <option>Aire Acondicionado</option>
                    <option>Lavadora</option>
                    <option>Refrigeradora</option>
                    <option>Congelador</option>
                    <option>Secadora</option>
                    <option>Otros</option>
                </select><br><br>

                <div id="divCantidad" style="display:none;">
                    <label>Cantidad de equipos:</label><br>
                    <input type="number" name="cantidad" min="1" value="1"><br><br>
                </div>

                <label>Observaciones:</label><br>
                <textarea name="observaciones"></textarea><br><br>

                <label>Fotos:</label><br>
                <input type="file" name="fotos" multiple><br><br>

                <button type="submit">💾 Guardar Registro</button>
            </form>

            <br><a href="{{ url_for('reportes') }}">📊 Ver Reportes</a>
        </body>
        </html>
    ''', datetime=datetime)

# Reportes
@app.route('/reportes')
def reportes():
    estado_filtro = request.args.get('estado')
    cliente_filtro = request.args.get('cliente')

    with sqlite3.connect(DB_NAME) as conn:
        df = pd.read_sql_query('SELECT * FROM visitas', conn)

    # Calcular estado y próxima visita
    df['estado'] = df.apply(lambda r: calcular_estado(r['fecha_mantenimiento'], r['meses']), axis=1)
    df['proxima_visita'] = df.apply(
        lambda r: (datetime.strptime(r['fecha_mantenimiento'], '%Y-%m-%d') + timedelta(days=r['meses'] * 30)).strftime('%Y-%m-%d'),
        axis=1
    )

    # Filtros
    if estado_filtro:
        df = df[df['estado'] == estado_filtro]
    if cliente_filtro:
        df = df[df['nombres'].str.contains(cliente_filtro, case=False, na=False)]

    # Ordenar por estado y fecha próxima visita
    estado_orden = ['Próximo', 'Atrasado', 'Vencido']
    df['estado_cat'] = pd.Categorical(df['estado'], categories=estado_orden, ordered=True)
    df = df.sort_values(['estado_cat', 'proxima_visita'], ascending=[True, True])

    # Sele


    # Seleccionar columnas a mostrar (ocultar id)
    columnas = [
        'nombres', 'apellidos', 'telefono', 'direccion',
        'fecha_mantenimiento', 'meses', 'proxima_visita',
        'tipo', 'tipo_equipo', 'cantidad', 'observaciones', 'estado'
    ]
    df = df[columnas]

    # Generar HTML agrupado por estado
    html = ""
    for estado in estado_orden:
        df_estado = df[df['estado'] == estado]
        if not df_estado.empty:
            html += f"<h3>{estado}</h3>"
            html += df_estado.to_html(classes='table table-bordered', index=False)
            html += "<br>"

    return render_template_string('''
        <h2>📊 Reporte de Visitas</h2>
        <form method="get">
            Estado:
            <select name="estado">
                <option value="">Todos</option>
                <option value="Próximo">Próximo</option>
                <option value="Atrasado">Atrasado</option>
                <option value="Vencido">Vencido</option>
            </select>
            Cliente: <input name="cliente">
            <input type="submit" value="Filtrar">
        </form>
        <br>
        <a href="{{ url_for('exportar_excel') }}">📁 Exportar a Excel</a>
        <br><br>{{ html|safe }}
        <br><a href="{{ url_for('index') }}">⬅️ Volver al registro</a>
    ''', html=html)

# Exportar a Excel
@app.route('/exportar_excel')
def exportar_excel():
    with sqlite3.connect(DB_NAME) as conn:
        df = pd.read_sql_query('SELECT * FROM visitas', conn)

    df['estado'] = df.apply(lambda r: calcular_estado(r['fecha_mantenimiento'], r['meses']), axis=1)
    df['proxima_visita'] = df.apply(
        lambda r: (datetime.strptime(r['fecha_mantenimiento'], '%Y-%m-%d') + timedelta(days=r['meses'] * 30)).strftime('%Y-%m-%d'),
        axis=1
    )

    # Ordenar igual que en la vista
    estado_orden = ['Próximo', 'Atrasado', 'Vencido']
    df['estado_cat'] = pd.Categorical(df['estado'], categories=estado_orden, ordered=True)
    df = df.sort_values(['estado_cat', 'proxima_visita'], ascending=[True, True])

    columnas = [
        'nombres', 'apellidos', 'telefono', 'direccion',
        'fecha_mantenimiento', 'meses', 'proxima_visita',
        'tipo', 'tipo_equipo', 'cantidad', 'observaciones', 'estado'
    ]
    df = df[columnas]

    file_path = 'reporte_visitas.xlsx'
    df.to_excel(file_path, index=False)
    return send_file(file_path, as_attachment=True)

if __name__ == '__main__':
    os.makedirs('static', exist_ok=True)
    app.run(debug=True)
