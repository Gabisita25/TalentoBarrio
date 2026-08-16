-- Crear la base de datos
CREATE DATABASE IF NOT EXISTS talentobarrio_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE talentobarrio_db;

-- 1. Tabla Usuarios (Clientes y Prestadores)
CREATE TABLE usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL, -- Para guardar contraseñas encriptadas (hash)
    telefono VARCHAR(20) NOT NULL,
    sector VARCHAR(100) NOT NULL, -- Ej: Mz. C, Sector 4
    rol ENUM('cliente', 'prestador', 'admin') DEFAULT 'cliente',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Tabla Categorías
CREATE TABLE categorias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE,
    icono VARCHAR(50) NULL -- Para referenciar el ícono visual o SVG
);

-- 3. Tabla Perfiles de Prestadores (Información extendida del rol 'prestador')
CREATE TABLE prestadores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL UNIQUE,
    categoria_id INT NOT NULL,
    descripcion TEXT,
    tarifa_estimada DECIMAL(10,2) NOT NULL,
    horario VARCHAR(100) NOT NULL,
    verificado BOOLEAN DEFAULT FALSE,
    comprobante_url VARCHAR(255) NULL,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE RESTRICT
);

-- 4. Tabla Solicitudes / Pedidos
CREATE TABLE solicitudes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cliente_id INT NOT NULL,
    prestador_id INT NOT NULL,
    descripcion TEXT NOT NULL,
    fecha_sugerida VARCHAR(100) NOT NULL,
    es_emergencia BOOLEAN DEFAULT FALSE,
    estado ENUM('pendiente', 'aceptada', 'completada', 'cancelada') DEFAULT 'pendiente',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cliente_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (prestador_id) REFERENCES prestadores(id) ON DELETE CASCADE
);

-- 5. Tabla Reseñas y Calificaciones
CREATE TABLE resenas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    solicitud_id INT NULL, -- Opcional: vincula la reseña directamente a una solicitud real
    cliente_id INT NOT NULL,
    prestador_id INT NOT NULL,
    estrellas TINYINT CHECK(estrellas BETWEEN 1 AND 5),
    comentario TEXT,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cliente_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (prestador_id) REFERENCES prestadores(id) ON DELETE CASCADE,
    FOREIGN KEY (solicitud_id) REFERENCES solicitudes(id) ON DELETE SET NULL
);

-- Insertar Categorías principales
INSERT INTO categorias (nombre) VALUES 
('Gasfitería'),
('Electricidad'),
('Tutorías'),
('Repostería'),
('Cuidado de personas'),
('Belleza');

-- Insertar Usuario Prestador (Luis Cárdenas)
INSERT INTO usuarios (nombre, email, password, telefono, sector, rol) 
VALUES ('Luis Cárdenas', 'luis@b.com', '1234', '987654321', 'Mz. D', 'prestador');

-- Obtener el ID del usuario recién insertado (asumiendo ID=1) e insertar su perfil de prestador
INSERT INTO prestadores (usuario_id, categoria_id, descripcion, tarifa_estimada, horario, verificado) 
VALUES (1, 2, 'Electricista certificado. Instalaciones, cortocircuitos y tableros.', 45.00, 'Todos los días 8am–8pm', TRUE);

SELECT 
    p.id AS prestador_id,
    u.nombre,
    c.nombre AS categoria,
    u.sector,
    p.horario,
    p.tarifa_estimada,
    p.verificado,
    p.descripcion,
    COALESCE(AVG(r.estrellas), 0) AS promedio_estrellas,
    COUNT(r.id) AS total_resenas
FROM
    prestadores p
        JOIN
    usuarios u ON p.usuario_id = u.id
        JOIN
    categorias c ON p.categoria_id = c.id
        LEFT JOIN
    resenas r ON p.id = r.prestador_id
GROUP BY p.id;

USE talentobarrio_db;

SHOW TABLES;