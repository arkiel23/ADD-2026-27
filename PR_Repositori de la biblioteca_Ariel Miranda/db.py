"""Configuración y gestión de conexiones. RA2: criterios 2.3, 2.4 y 2.9."""
import os
from contextlib import contextmanager, closing

CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': int(os.getenv('MYSQL_PORT', '3306')),
    'user': 'aaa',
    'password': '123456',
    'database': 'biblioteca',
    'charset': 'utf8mb4',
    'connection_timeout': 5,
    'autocommit': False,
}


def conectar():
    """Abre una conexión nueva. El conector se importa solo cuando se necesita."""
    import mysql.connector
    return mysql.connector.connect(**CONFIG)


@contextmanager
def consulta():
    """Cursor de lectura; siempre libera los recursos."""
    with closing(conectar()) as conexion:
        with closing(conexion.cursor(dictionary=True, buffered=True)) as cursor:
            yield cursor


@contextmanager
def transaccion():
    """Guarda todas las operaciones juntas o las deshace si hay un error."""
    with closing(conectar()) as conexion:
        with closing(conexion.cursor(dictionary=True, buffered=True)) as cursor:
            try:
                yield cursor
                conexion.commit()
            except BaseException:
                conexion.rollback()
                raise


def comprobar_configuracion():
    """Comprueba la conexión y que existan las cuatro tablas."""
    with consulta() as cursor:
        for tabla in ('autor', 'llibre', 'soci', 'prestec'):
            cursor.execute(f'SELECT 1 FROM {tabla} LIMIT 0')
            cursor.fetchall()


def configurar_mysql(administrador, contrasena):
    """Prepara una instalación local con permisos de administrador.

    No borra datos ni tablas. La contraseña del administrador no se guarda.
    """
    import mysql.connector

    if CONFIG['host'] not in ('localhost', '127.0.0.1', '::1'):
        raise ValueError('La configuración automática solo es para MySQL local.')

    with closing(mysql.connector.connect(
        host=CONFIG['host'], port=CONFIG['port'], user=administrador,
        password=contrasena, connection_timeout=5, charset='utf8mb4',
        autocommit=True,
    )) as conexion:
        with closing(conexion.cursor()) as cursor:
            cursor.execute('CREATE DATABASE IF NOT EXISTS biblioteca CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
            cursor.execute("CREATE USER IF NOT EXISTS 'aaa'@'localhost' IDENTIFIED BY %s", (CONFIG['password'],))
            cursor.execute("ALTER USER 'aaa'@'localhost' IDENTIFIED BY %s", (CONFIG['password'],))
            cursor.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON biblioteca.* TO 'aaa'@'localhost'")
            cursor.execute('USE biblioteca')
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS autor (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nom VARCHAR(100) NOT NULL,
                    pais VARCHAR(50)
                ) ENGINE=InnoDB
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS llibre (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    titol VARCHAR(150) NOT NULL,
                    any_pub SMALLINT,
                    disponibles INT NOT NULL DEFAULT 1 CHECK (disponibles >= 0),
                    autor_id INT NOT NULL,
                    CONSTRAINT fk_llibre_autor FOREIGN KEY (autor_id) REFERENCES autor(id)
                ) ENGINE=InnoDB
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS soci (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nom VARCHAR(100) NOT NULL,
                    email VARCHAR(120) NOT NULL UNIQUE
                ) ENGINE=InnoDB
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS prestec (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    soci_id INT NOT NULL,
                    llibre_id INT NOT NULL,
                    data_prestec DATE NOT NULL,
                    data_retorn DATE NULL,
                    CONSTRAINT fk_prestec_soci FOREIGN KEY (soci_id) REFERENCES soci(id),
                    CONSTRAINT fk_prestec_llibre FOREIGN KEY (llibre_id) REFERENCES llibre(id)
                ) ENGINE=InnoDB
            """)
