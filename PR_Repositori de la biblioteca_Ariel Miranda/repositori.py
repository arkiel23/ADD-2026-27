"""API de la biblioteca: el backend no necesita importar MySQL ni escribir SQL."""
from dataclasses import dataclass
from datetime import date
from db import consulta, transaccion


@dataclass(frozen=True)
class Libro:
    id: int
    titulo: str
    anio_publicacion: int | None
    disponibles: int
    autor: str


@dataclass(frozen=True)
class Socio:
    id: int
    nombre: str
    email: str


@dataclass(frozen=True)
class Prestamo:
    id: int
    socio_id: int
    libro_id: int
    fecha_prestamo: date
    fecha_devolucion: date | None


class ErrorRepositorio(Exception):
    """Error de negocio comprensible para el backend."""


class ErrorDatos(ErrorRepositorio):
    """Los datos de entrada no son válidos."""


class ErrorConflicto(ErrorRepositorio):
    """La operación no es compatible con el estado actual."""


class ErrorNoEncontrado(ErrorRepositorio):
    """No existe el recurso solicitado."""


SQL_LIBROS = """
    SELECT l.id, l.titol AS titulo, l.any_pub AS anio_publicacion,
           l.disponibles, a.nom AS autor
    FROM llibre l JOIN autor a ON a.id = l.autor_id
"""


def llistar_llibres() -> list[Libro]:
    """Devuelve todos los libros con su autor, ordenados por ID."""
    with consulta() as cursor:
        cursor.execute(SQL_LIBROS + ' ORDER BY l.id')
        return [Libro(**fila) for fila in cursor.fetchall()]


def cercar(texto: str) -> list[Libro]:
    """Busca por título o autor; devuelve [] si no hay resultados."""
    patron = '%' + texto.strip().replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'
    with consulta() as cursor:
        cursor.execute(SQL_LIBROS + " WHERE l.titol LIKE %s ESCAPE '!' OR a.nom LIKE %s ESCAPE '!' ORDER BY l.id",
                       (patron, patron))
        return [Libro(**fila) for fila in cursor.fetchall()]


def alta_soci(nombre: str, email: str) -> Socio:
    """Crea un socio y devuelve su ficha. Rechaza datos vacíos y correos duplicados."""
    nombre, email = nombre.strip(), email.strip()
    if not nombre or not email or '@' not in email or len(nombre) > 100 or len(email) > 120:
        raise ErrorDatos('Nombre o correo no válido.')
    with transaccion() as cursor:
        cursor.execute('SELECT id FROM soci WHERE email = %s', (email,))
        if cursor.fetchone() is not None:
            raise ErrorConflicto('El correo ya está registrado.')
        try:
            cursor.execute('INSERT INTO soci (nom, email) VALUES (%s, %s)', (nombre, email))
        except Exception as error:
            if getattr(error, 'errno', None) == 1062:
                raise ErrorConflicto('El correo ya está registrado.') from error
            raise
        return Socio(cursor.lastrowid, nombre, email)


def prestar(socio_id: int, libro_id: int) -> Prestamo:
    """Descuenta un ejemplar y registra el préstamo en una sola transacción."""
    hoy = date.today()
    with transaccion() as cursor:
        # UPDATE condicional: evita existencias negativas y préstamos simultáneos de la última unidad.
        cursor.execute('UPDATE llibre SET disponibles = disponibles - 1 WHERE id = %s AND disponibles > 0', (libro_id,))
        if cursor.rowcount != 1:
            raise ErrorConflicto('Libro inexistente o sin ejemplares disponibles.')
        # Si el socio no existe, también se deshace el descuento anterior.
        cursor.execute('SELECT id FROM soci WHERE id = %s', (socio_id,))
        if cursor.fetchone() is None:
            raise ErrorNoEncontrado('El socio no existe.')
        cursor.execute('INSERT INTO prestec (soci_id, llibre_id, data_prestec) VALUES (%s, %s, %s)',
                       (socio_id, libro_id, hoy))
        return Prestamo(cursor.lastrowid, socio_id, libro_id, hoy, None)


def retornar(prestamo_id: int) -> Prestamo:
    """Marca la devolución y repone un ejemplar, una sola vez."""
    hoy = date.today()
    with transaccion() as cursor:
        cursor.execute('UPDATE prestec SET data_retorn = %s WHERE id = %s AND data_retorn IS NULL', (hoy, prestamo_id))
        if cursor.rowcount != 1:
            raise ErrorConflicto('Préstamo inexistente o ya devuelto.')
        cursor.execute('SELECT soci_id, llibre_id, data_prestec FROM prestec WHERE id = %s', (prestamo_id,))
        fila = cursor.fetchone()
        cursor.execute('UPDATE llibre SET disponibles = disponibles + 1 WHERE id = %s', (fila['llibre_id'],))
        if cursor.rowcount != 1:
            raise ErrorRepositorio('No se pudo reponer el ejemplar.')
        return Prestamo(prestamo_id, fila['soci_id'], fila['llibre_id'], fila['data_prestec'], hoy)


# Alias en español; se conservan los nombres exactos que pide el enunciado.
listar_libros = llistar_llibres
buscar = cercar
alta_socio = alta_soci
devolver = retornar
