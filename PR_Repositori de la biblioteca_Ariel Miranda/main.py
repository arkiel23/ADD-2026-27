"""Backend REST: importa el repositorio, nunca MySQL ni SQL."""
import logging
from fastapi import FastAPI, Path, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from repositori import (
    Libro, Socio, Prestamo, ErrorRepositorio, ErrorDatos,
    ErrorConflicto, ErrorNoEncontrado,
    llistar_llibres, cercar, alta_soci, prestar, retornar,
)

app = FastAPI(
    title='Biblioteca - ADD',
    description='API REST de gestión de libros, socios y préstamos. 2.º DAM, curso 2026-27.',
    version='1.0.0',
)


class DatosSocio(BaseModel):
    nombre: str = Field(min_length=1, max_length=100, examples=['Ana Pérez'])
    email: str = Field(min_length=3, max_length=120, examples=['ana@example.com'])


class DatosPrestamo(BaseModel):
    socio_id: int = Field(gt=0, examples=[1])
    libro_id: int = Field(gt=0, examples=[1])


@app.exception_handler(ErrorRepositorio)
async def gestionar_error(request: Request, error: ErrorRepositorio):
    """Traduce las excepciones de negocio a respuestas HTTP."""
    if isinstance(error, ErrorDatos):
        codigo = 400
    elif isinstance(error, ErrorNoEncontrado):
        codigo = 404
    elif isinstance(error, ErrorConflicto):
        codigo = 409
    else:
        codigo = 500
    return JSONResponse(status_code=codigo, content={
        'detail': str(error) if codigo != 500 else 'Error interno del repositorio.'
    })


@app.exception_handler(Exception)
async def gestionar_error_tecnico(request: Request, error: Exception):
    """No expone consultas SQL, credenciales ni detalles técnicos al cliente."""
    logging.getLogger(__name__).error('Error interno en %s', request.url.path, exc_info=error)
    return JSONResponse(status_code=500, content={'detail': 'Error interno del servidor.'})


@app.get('/', tags=['Inicio'])
def inicio() -> dict[str, str]:
    return {'mensaje': 'API de la biblioteca', 'documentacion': '/docs'}


@app.get('/libros', response_model=list[Libro], tags=['Libros'])
def listar_libros():
    """Lista los libros y sus ejemplares disponibles."""
    return llistar_llibres()


@app.get('/libros/buscar', response_model=list[Libro], tags=['Libros'])
def buscar_libros(texto: str = Query(min_length=1, max_length=150)):
    """Busca libros por título o autor."""
    return cercar(texto)


@app.post('/socios', response_model=Socio, status_code=201, tags=['Socios'],
          responses={400: {'description': 'Datos no válidos'}, 409: {'description': 'Correo duplicado'}})
def crear_socio(datos: DatosSocio):
    return alta_soci(datos.nombre, datos.email)


@app.post('/prestamos', response_model=Prestamo, status_code=201, tags=['Préstamos'],
          responses={404: {'description': 'Socio inexistente'}, 409: {'description': 'Libro inexistente o agotado'}})
def crear_prestamo(datos: DatosPrestamo):
    return prestar(datos.socio_id, datos.libro_id)


@app.put('/prestamos/{prestamo_id}/devolver', response_model=Prestamo, tags=['Préstamos'],
         responses={409: {'description': 'Préstamo inexistente o ya devuelto'}})
def devolver_prestamo(prestamo_id: int = Path(gt=0)):
    return retornar(prestamo_id)


# Comprobaciones exigidas por el enunciado.
from uuid import uuid4
from getpass import getpass
import argparse
import sys
import db


def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)
    print('[OK]', mensaje)


def esperar_error(operacion, mensaje):
    try:
        operacion()
    except ErrorRepositorio:
        print('[OK]', mensaje)
    else:
        raise AssertionError('Se esperaba un error: ' + mensaje)


def estado(libro_id):
    with db.consulta() as cursor:
        cursor.execute('SELECT disponibles FROM llibre WHERE id = %s', (libro_id,))
        disponibles = cursor.fetchone()['disponibles']
        cursor.execute('SELECT COUNT(*) AS total FROM prestec WHERE llibre_id = %s', (libro_id,))
        return disponibles, cursor.fetchone()['total']


def ejecutar_pruebas():
    marca = 'ADD-' + uuid4().hex
    email = marca + '@ejemplo.test'
    print('=== RA2 | BIBLIOTECA | PRUEBAS ===')
    autor_id = libro_id = agotado_id = socio_id = None
    datos_creados = False
    try:
        # Datos independientes: no se presupone que existan IDs concretos.
        with db.transaccion() as cursor:
            cursor.execute('INSERT INTO autor (nom) VALUES (%s)', (marca,))
            autor_id = cursor.lastrowid
            cursor.execute('INSERT INTO llibre (titol, disponibles, autor_id) VALUES (%s, %s, %s)', (marca + ' disponible', 2, autor_id))
            libro_id = cursor.lastrowid
            cursor.execute('INSERT INTO llibre (titol, disponibles, autor_id) VALUES (%s, %s, %s)', (marca + ' agotado', 0, autor_id))
            agotado_id = cursor.lastrowid
        datos_creados = True
        comprobar(any(isinstance(l, Libro) and l.id == libro_id for l in llistar_llibres()), 'Listar libros devuelve objetos Libro')
        comprobar(len(cercar(marca)) == 2, 'Buscar libros por texto')
        comprobar(cercar(marca + '-inexistente') == [], 'Buscar sin resultados devuelve lista vacia')
        comprobar(cercar("' OR 1=1 -- " + marca) == [], 'Busqueda parametrizada: entrada SQL tratada como texto')
        socio = alta_soci('Socio de prueba', email)
        socio_id = socio.id
        comprobar(isinstance(socio, Socio), 'Alta de socio correcta')
        esperar_error(lambda: alta_soci('Duplicado', email), 'Correo duplicado rechazado')
        esperar_error(lambda: alta_soci('', ''), 'Datos de socio invalidos rechazados')
        prestamo = prestar(socio.id, libro_id)
        comprobar(isinstance(prestamo, Prestamo) and estado(libro_id) == (1, 1), 'Prestamo: commit de descuento e insercion')
        esperar_error(lambda: prestar(socio.id, agotado_id), 'Prestamo sin existencias rechazado')
        comprobar(estado(agotado_id) == (0, 0), 'Libro agotado permanece sin cambios')
        # Elegir un ID inexistente (normalmente -1); verificarlo antes.
        inexistente = -1
        with db.consulta() as cursor:
            while True:
                cursor.execute('SELECT id FROM soci WHERE id = %s', (inexistente,))
                if cursor.fetchone() is None:
                    break
                inexistente -= 1
        esperar_error(lambda: prestar(inexistente, libro_id), 'Socio inexistente: fallo despues del descuento')
        comprobar(estado(libro_id) == (1, 1), 'Rollback: stock y prestamos intactos')
        devolucion = retornar(prestamo.id)
        comprobar(devolucion.fecha_devolucion is not None and estado(libro_id) == (2, 1), 'Devolucion: commit y reposicion del ejemplar')
        esperar_error(lambda: retornar(prestamo.id), 'Segunda devolucion rechazada')
        comprobar(estado(libro_id) == (2, 1), 'Doble devolucion no incrementa el stock')
        inexistente = -1
        with db.consulta() as cursor:
            while True:
                cursor.execute('SELECT id FROM prestec WHERE id = %s', (inexistente,))
                if cursor.fetchone() is None:
                    break
                inexistente -= 1
        esperar_error(lambda: retornar(inexistente), 'Devolucion de prestamo inexistente rechazada')
    finally:
        if datos_creados:
            # Borrar solo las filas de esta ejecución, en orden de claves foráneas.
            with db.transaccion() as cursor:
                for id_libro in (libro_id, agotado_id):
                    if id_libro is not None:
                        cursor.execute('DELETE FROM prestec WHERE llibre_id = %s', (id_libro,))
                        cursor.execute('DELETE FROM llibre WHERE id = %s', (id_libro,))
                if socio_id is not None:
                    cursor.execute('DELETE FROM soci WHERE id = %s AND email = %s', (socio_id, email))
                if autor_id is not None:
                    cursor.execute('DELETE FROM autor WHERE id = %s AND nom = %s', (autor_id, marca))
            with db.consulta() as cursor:
                cursor.execute('SELECT COUNT(*) AS total FROM autor WHERE nom = %s', (marca,))
                autores = cursor.fetchone()['total']
                cursor.execute('SELECT COUNT(*) AS total FROM soci WHERE email = %s', (email,))
                socios = cursor.fetchone()['total']
                cursor.execute('SELECT COUNT(*) AS total FROM llibre WHERE autor_id = %s', (autor_id,))
                libros = cursor.fetchone()['total']
                cursor.execute('SELECT COUNT(*) AS total FROM prestec WHERE llibre_id IN (%s, %s)', (libro_id, agotado_id))
                prestamos = cursor.fetchone()['total']
            comprobar(autores == socios == libros == prestamos == 0, 'Limpieza: sin registros de prueba restantes')
    print('RESULTADO: todas las pruebas superadas.')


def preparar_base_datos(forzar=False):
    """Si falta la configuración, solicita permiso para prepararla."""
    if not forzar:
        try:
            db.comprobar_configuracion()
            return
        except Exception as error:
            if getattr(error, 'errno', None) not in (1044, 1045, 1049, 1146):
                raise
            print('MySQL necesita la configuración inicial del proyecto.')

    if db.CONFIG['host'] not in ('localhost', '127.0.0.1', '::1'):
        raise ValueError('Solicita al administrador del servidor remoto que prepare biblioteca y el usuario aaa.')
    print('Se creará la base biblioteca, sus tablas y el usuario aaa (123456).')
    print('Si aaa ya existe, se actualizará su contraseña. No se borrarán tablas ni datos.')
    if input('¿Continuar con la configuración? [s/N]: ').strip().lower() not in ('s', 'si', 'sí'):
        raise ValueError('Configuración cancelada. No se pueden iniciar las pruebas.')
    administrador = input('Usuario administrador de MySQL [root]: ').strip() or 'root'
    contrasena = getpass('Contraseña del administrador de MySQL: ')
    db.configurar_mysql(administrador, contrasena)
    db.comprobar_configuracion()
    print('[OK] MySQL configurado correctamente.')


def principal():
    parser = argparse.ArgumentParser(description='Biblioteca ADD: configuración y pruebas')
    parser.add_argument('--configurar', action='store_true', help='Configura MySQL y después ejecuta las pruebas')
    argumentos = parser.parse_args()
    try:
        preparar_base_datos(argumentos.configurar)
        ejecutar_pruebas()
        return 0
    except (KeyboardInterrupt, EOFError):
        print('Operación cancelada.')
    except Exception as error:
        codigo = getattr(error, 'errno', None)
        if codigo in (1044, 1045, 1142, 1227):
            print('ERROR: MySQL ha rechazado el acceso o faltan permisos de administrador. Comprueba las credenciales e inténtalo de nuevo.')
        elif codigo in (2002, 2003, 2005, 2013):
            print('ERROR: No se puede conectar a MySQL. Comprueba que el servicio está iniciado y el servidor y puerto son correctos.')
        elif codigo == 1819:
            print('ERROR: La política de contraseñas de MySQL no permite 123456. Consulta al administrador.')
        else:
            print(f'ERROR: {error}')
        print('Las pruebas no han finalizado correctamente.')
    return 1


if __name__ == '__main__':
    sys.exit(principal())
