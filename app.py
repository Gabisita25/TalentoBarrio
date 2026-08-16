from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)

# ==========================================
# CONFIGURACIÓN
# ==========================================

CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = (
    'mysql+pymysql://root:123456@localhost:3307/talentobarrio_db'
)

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# ==========================================
# MODELOS
# ==========================================

class Usuario(db.Model):
    __tablename__ = 'usuarios'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    telefono = db.Column(db.String(20), nullable=False)
    sector = db.Column(db.String(100), nullable=False)
    rol = db.Column(
        db.Enum('cliente', 'prestador', 'admin'),
        default='cliente'
    )
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)


class Categoria(db.Model):
    __tablename__ = 'categorias'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    icono = db.Column(db.String(50))


class Prestador(db.Model):
    __tablename__ = 'prestadores'

    id = db.Column(db.Integer, primary_key=True)

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey('usuarios.id'),
        nullable=False,
        unique=True
    )

    categoria_id = db.Column(
        db.Integer,
        db.ForeignKey('categorias.id'),
        nullable=False
    )

    descripcion = db.Column(db.Text)

    tarifa_estimada = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    horario = db.Column(db.String(100), nullable=False)

    verificado = db.Column(
        db.Boolean,
        default=False
    )

    comprobante_url = db.Column(db.String(255))


class Solicitud(db.Model):
    __tablename__ = 'solicitudes'

    id = db.Column(db.Integer, primary_key=True)

    cliente_id = db.Column(
        db.Integer,
        db.ForeignKey('usuarios.id'),
        nullable=False
    )

    prestador_id = db.Column(
        db.Integer,
        db.ForeignKey('prestadores.id'),
        nullable=False
    )

    descripcion = db.Column(db.Text, nullable=False)

    fecha_sugerida = db.Column(
        db.String(100),
        nullable=False
    )

    es_emergencia = db.Column(
        db.Boolean,
        default=False
    )

    estado = db.Column(
        db.Enum(
            'pendiente',
            'aceptada',
            'completada',
            'cancelada'
        ),
        default='pendiente'
    )

    creado_en = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


class Resena(db.Model):
    __tablename__ = 'resenas'

    id = db.Column(db.Integer, primary_key=True)

    solicitud_id = db.Column(
        db.Integer,
        db.ForeignKey('solicitudes.id'),
        nullable=True
    )

    cliente_id = db.Column(
        db.Integer,
        db.ForeignKey('usuarios.id'),
        nullable=False
    )

    prestador_id = db.Column(
        db.Integer,
        db.ForeignKey('prestadores.id'),
        nullable=False
    )

    estrellas = db.Column(
        db.Integer,
        nullable=False
    )

    comentario = db.Column(db.Text)

    fecha = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

with app.app_context():
    db.create_all()

# ==========================================
# CATEGORÍAS
# ==========================================

@app.route('/api/categorias', methods=['GET'])
def obtener_categorias():

    categorias = Categoria.query.all()

    resultado = []

    for categoria in categorias:
        resultado.append({
            'id': categoria.id,
            'nombre': categoria.nombre,
            'icono': categoria.icono
        })

    return jsonify(resultado), 200


# ==========================================
# PRESTADORES
# ==========================================

@app.route('/api/prestadores', methods=['GET'])
def obtener_prestadores():

    prestadores = Prestador.query.all()

    resultado = []

    for p in prestadores:

        usuario = Usuario.query.get(p.usuario_id)
        categoria = Categoria.query.get(p.categoria_id)

        resenas = Resena.query.filter_by(
            prestador_id=p.id
        ).all()

        if resenas:
            promedio = sum(
                r.estrellas for r in resenas
            ) / len(resenas)
        else:
            promedio = 0

        resultado.append({
            'id': p.id,
            'usuario_id': p.usuario_id,
            'nombre': usuario.nombre,
            'email': usuario.email,
            'telefono': usuario.telefono,
            'oficio': categoria.nombre,
            'categoria_id': p.categoria_id,
            'sector': usuario.sector,
            'tarifa': float(p.tarifa_estimada),
            'horario': p.horario,
            'verificado': bool(p.verificado),
            'descripcion': p.descripcion,
            'rating': round(promedio, 1),
            'total_resenas': len(resenas)
        })

    return jsonify(resultado), 200

@app.route('/api/resenas', methods=['POST'])
def crear_resena():

    data = request.get_json() or {}

    solicitud_id = data.get('solicitud_id')
    cliente_id = data.get('cliente_id')
    prestador_id = data.get('prestador_id')
    estrellas = data.get('estrellas')
    comentario = data.get('comentario', '')

    # Validar datos obligatorios
    if not cliente_id or not prestador_id or not estrellas:
        return jsonify({
            'error': 'Faltan datos para crear la reseña'
        }), 400

    # Validar estrellas
    try:
        estrellas = int(estrellas)
    except (TypeError, ValueError):
        return jsonify({
            'error': 'La calificación debe ser un número'
        }), 400

    if estrellas < 1 or estrellas > 5:
        return jsonify({
            'error': 'La calificación debe estar entre 1 y 5 estrellas'
        }), 400

    # Crear la reseña
    nueva_resena = Resena(
        solicitud_id=solicitud_id,
        cliente_id=cliente_id,
        prestador_id=prestador_id,
        estrellas=estrellas,
        comentario=comentario
    )

    db.session.add(nueva_resena)
    db.session.commit()

    return jsonify({
        'mensaje': 'Reseña publicada correctamente',
        'resena': {
            'id': nueva_resena.id,
            'solicitud_id': nueva_resena.solicitud_id,
            'cliente_id': nueva_resena.cliente_id,
            'prestador_id': nueva_resena.prestador_id,
            'estrellas': nueva_resena.estrellas,
            'comentario': nueva_resena.comentario
        }
    }), 201


# ==========================================
# LOGIN
# ==========================================

@app.route('/api/login', methods=['POST'])
def login():

    data = request.get_json()

    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({
            'error': 'Correo y contraseña son obligatorios'
        }), 400

    usuario = Usuario.query.filter_by(
        email=email
    ).first()

    if usuario and check_password_hash(
        usuario.password,
        password
    ):

        return jsonify({
            'mensaje': 'Inicio de sesión exitoso',
            'usuario': {
                'id': usuario.id,
                'nombre': usuario.nombre,
                'email': usuario.email,
                'telefono': usuario.telefono,
                'sector': usuario.sector,
                'rol': usuario.rol
            }
        }), 200

    return jsonify({
        'error': 'Credenciales inválidas'
    }), 401


# ==========================================
# REGISTRO
# ==========================================

@app.route('/api/registro', methods=['POST'])
def registrar_usuario():

    data = request.get_json() or {}

    nombre = data.get('nombre')
    email = data.get('email')
    password = data.get('password')
    telefono = data.get('telefono')
    sector = data.get('sector')
    rol = data.get('rol', 'cliente')

    # Datos adicionales del prestador
    categoria_id = data.get('categoria_id')
    descripcion = data.get('descripcion')
    tarifa_estimada = data.get('tarifa_estimada')
    horario = data.get('horario')
    comprobante_url = data.get('comprobante_url')

    # ==========================================
    # VALIDACIONES BÁSICAS
    # ==========================================

    if not all([
        nombre,
        email,
        password,
        telefono,
        sector
    ]):
        return jsonify({
            'error': 'Todos los campos son obligatorios'
        }), 400

    # Verificar que el rol sea válido
    if rol not in ['cliente', 'prestador', 'admin']:
        return jsonify({
            'error': 'Rol inválido'
        }), 400

    # ==========================================
    # VERIFICAR EMAIL
    # ==========================================

    usuario_existente = Usuario.query.filter_by(
        email=email
    ).first()

    if usuario_existente:
        return jsonify({
            'error': 'El correo ya está registrado'
        }), 400

    # ==========================================
    # SI ES PRESTADOR, VALIDAR SUS DATOS
    # ==========================================

    if rol == 'prestador':

        if not categoria_id:
            return jsonify({
                'error': 'Debes seleccionar una categoría'
            }), 400

        if not descripcion:
            return jsonify({
                'error': 'Debes ingresar una descripción de tus servicios'
            }), 400

        if not tarifa_estimada:
            return jsonify({
                'error': 'Debes ingresar una tarifa estimada'
            }), 400

        if not horario:
            return jsonify({
                'error': 'Debes ingresar tu horario'
            }), 400

        # Comprobar que exista la categoría
        categoria = Categoria.query.get(categoria_id)

        if not categoria:
            return jsonify({
                'error': 'La categoría seleccionada no existe'
            }), 404

    # ==========================================
    # CREAR USUARIO
    # ==========================================

    password_hash = generate_password_hash(
        password,
        method='pbkdf2:sha256'
    )

    nuevo_usuario = Usuario(
        nombre=nombre,
        email=email,
        password=password_hash,
        telefono=telefono,
        sector=sector,
        rol=rol
    )

    db.session.add(nuevo_usuario)

    # Flush obtiene el ID del usuario antes del commit
    db.session.flush()

    # ==========================================
    # CREAR PERFIL DE PRESTADOR
    # ==========================================

    if rol == 'prestador':

        nuevo_prestador = Prestador(
            usuario_id=nuevo_usuario.id,
            categoria_id=int(categoria_id),
            descripcion=descripcion,
            tarifa_estimada=float(tarifa_estimada),
            horario=horario,
            verificado=False,
            comprobante_url=comprobante_url
        )

        db.session.add(nuevo_prestador)

    # ==========================================
    # GUARDAR TODO
    # ==========================================

    db.session.commit()

    return jsonify({
        'mensaje': 'Usuario registrado exitosamente',
        'usuario': {
            'id': nuevo_usuario.id,
            'nombre': nuevo_usuario.nombre,
            'email': nuevo_usuario.email,
            'rol': nuevo_usuario.rol
        }
    }), 201


# ==========================================
# CREAR SOLICITUD
# ==========================================

@app.route('/api/solicitudes', methods=['POST'])
def crear_solicitud():

    data = request.get_json()

    cliente_id = data.get('cliente_id')
    prestador_id = data.get('prestador_id')
    descripcion = data.get('descripcion')
    fecha_sugerida = data.get('fecha_sugerida')
    es_emergencia = data.get(
        'es_emergencia',
        False
    )

    if not cliente_id:
        return jsonify({
            'error': 'Debes iniciar sesión'
        }), 401

    if not prestador_id or not descripcion or not fecha_sugerida:
        return jsonify({
            'error': 'Faltan datos de la solicitud'
        }), 400

    cliente = Usuario.query.get(cliente_id)

    prestador = Prestador.query.get(prestador_id)

    if not cliente:
        return jsonify({
            'error': 'El usuario no existe'
        }), 404

    if not prestador:
        return jsonify({
            'error': 'El prestador no existe'
        }), 404

    nueva_solicitud = Solicitud(
        cliente_id=cliente_id,
        prestador_id=prestador_id,
        descripcion=descripcion,
        fecha_sugerida=fecha_sugerida,
        es_emergencia=es_emergencia
    )

    db.session.add(nueva_solicitud)
    db.session.commit()

    return jsonify({
        'mensaje': 'Solicitud creada correctamente',
        'id': nueva_solicitud.id
    }), 201


# ==========================================
# OBTENER SOLICITUDES DEL CLIENTE
# ==========================================

@app.route('/api/solicitudes/cliente/<int:cliente_id>', methods=['GET'])
def obtener_solicitudes_cliente(cliente_id):

    solicitudes = Solicitud.query.filter_by(
        cliente_id=cliente_id
    ).order_by(
        Solicitud.id.desc()
    ).all()

    resultado = []

    for s in solicitudes:

        prestador = Prestador.query.get(
            s.prestador_id
        )

        usuario = Usuario.query.get(
            prestador.usuario_id
        )

        resultado.append({
            'id': s.id,
            'prestadorId': prestador.id,
            'prestador': usuario.nombre,
            'descripcion': s.descripcion,
            'fecha': s.fecha_sugerida,
            'emergencia': bool(s.es_emergencia),
            'estado': s.estado
        })

    return jsonify(resultado), 200

# ==========================================
# OBTENER SOLICITUDES DEL PRESTADOR
# ==========================================

@app.route('/api/solicitudes/prestador/<int:prestador_id>', methods=['GET'])
def obtener_solicitudes_prestador(prestador_id):

    solicitudes = Solicitud.query.filter_by(
        prestador_id=prestador_id
    ).order_by(
        Solicitud.id.desc()
    ).all()

    resultado = []

    for s in solicitudes:

        cliente = Usuario.query.get(s.cliente_id)

        resultado.append({
            'id': s.id,
            'clienteId': cliente.id,
            'cliente': cliente.nombre,
            'descripcion': s.descripcion,
            'fecha': s.fecha_sugerida,
            'emergencia': bool(s.es_emergencia),
            'estado': s.estado
        })

    return jsonify(resultado), 200


# ==========================================
# CANCELAR SOLICITUD
# ==========================================

@app.route('/api/solicitudes/<int:id>/cancelar', methods=['PUT'])
def cancelar_solicitud(id):

    solicitud = Solicitud.query.get(id)

    if not solicitud:
        return jsonify({
            'error': 'Solicitud no encontrada'
        }), 404

    solicitud.estado = 'cancelada'

    db.session.commit()

    return jsonify({
        'mensaje': 'Solicitud cancelada correctamente'
    }), 200

# ==========================================
# CAMBIAR ESTADO DE UNA SOLICITUD
# ==========================================

@app.route('/api/solicitudes/<int:id>/estado', methods=['PUT'])
def cambiar_estado_solicitud(id):

    solicitud = Solicitud.query.get(id)

    if not solicitud:
        return jsonify({
            'error': 'Solicitud no encontrada'
        }), 404

    data = request.get_json() or {}

    nuevo_estado = data.get('estado')

    estados_validos = [
        'pendiente',
        'aceptada',
        'completada',
        'cancelada'
    ]

    if nuevo_estado not in estados_validos:
        return jsonify({
            'error': 'Estado no válido'
        }), 400

    solicitud.estado = nuevo_estado

    db.session.commit()

    return jsonify({
        'mensaje': 'Estado actualizado correctamente',
        'estado': solicitud.estado
    }), 200


# ==========================================
# INICIAR SERVIDOR
# ==========================================

if __name__ == '__main__':

    print('==========================================')
    print('   TALENTOBARRIO - SERVIDOR INICIADO')
    print('==========================================')
    print('Servidor: http://127.0.0.1:5000')
    print('Base de datos: talentobarrio_db')
    print('==========================================')

    app.run(
        debug=True,
        port=5000
    )