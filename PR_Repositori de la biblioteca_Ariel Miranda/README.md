# ADD — RA2: Biblioteca

**Grupo:** 2.º DAM · **Curso:** 2026-27

## Archivos

- `db.py`: configuración, conexión y transacciones de MySQL.
- `repositori.py`: funciones y dataclasses del repositorio.
- `main.py`: aplicación FastAPI y comprobaciones obligatorias del enunciado.
- `README.md`: instalación y mapa de criterios.

## Instalación y configuración (sin Workbench)

Requisitos: Python 3.10 o posterior, MySQL Server instalado y en ejecución, y acceso a una cuenta administradora de MySQL para la primera configuración. Desde la carpeta del proyecto:

```powershell
python -m pip install mysql-connector-python fastapi uvicorn
python main.py
```

Si la base de datos, el usuario o las tablas todavía no existen, el programa ofrece configurarlos desde la terminal. Responde `s`, indica el administrador (por defecto `root`) y escribe su contraseña de MySQL (no la de Windows). No se muestra al teclearla ni se guarda en el código. Si el usuario `aaa` ya existe, la configuración actualiza su contraseña previa confirmación. No elimina tablas ni registros existentes.

| Parámetro                   | Valor      |
| --------------------------- | ---------- |
| Servidor                    | localhost  |
| Puerto                      | 3306       |
| Usuario de la aplicación    | aaa        |
| Contraseña de la aplicación | 123456     |
| Base de datos               | biblioteca |

`db.configurar_mysql()` crea la base y las tablas `autor`, `llibre`, `soci` y `prestec`, y concede al usuario de la aplicación permisos de SELECT, INSERT, UPDATE y DELETE. El administrador ejecuta la creación de tablas. La contraseña sencilla es únicamente para este ejercicio local; si la política del servidor la rechaza, debe consultarse al administrador.

Para repetir la configuración expresamente:

```powershell
python main.py --configurar
```

Tras configurarse, `main.py` ejecuta las pruebas obligatorias. En ejecuciones siguientes, si todo está configurado, no solicita la contraseña del administrador. Para un servidor remoto, `MYSQL_HOST` y `MYSQL_PORT` permiten indicar el destino, pero el administrador de ese servidor debe preparar previamente la base y los permisos del usuario.

## Ejecutar FastAPI

Después de comprobar que `python main.py` funciona:

```powershell
python -m uvicorn main:app --reload
```

Abrir http://127.0.0.1:8000/docs para utilizar Swagger. Las pruebas eliminan sus libros temporales; para probar préstamos manualmente, se necesita un libro existente.

| Método | Ruta                                | Función             |
| ------ | ----------------------------------- | ------------------- |
| GET    | `/libros`                           | `llistar_llibres()` |
| GET    | `/libros/buscar?texto=...`          | `cercar()`          |
| POST   | `/socios`                           | `alta_soci()`       |
| POST   | `/prestamos`                        | `prestar()`         |
| PUT    | `/prestamos/{prestamo_id}/devolver` | `retornar()`        |

## Mapa función → criterio

| Función o archivo                   | Criterio RA2          | Aplicación                                                                            |
| ----------------------------------- | --------------------- | ------------------------------------------------------------------------------------- |
| `db.conectar()`                     | 2.3, 2.4              | Selección y configuración del conector MySQL.                                         |
| `db.configurar_mysql()`             | 2.5                   | Creación de tablas, claves primarias y foráneas.                                      |
| `llistar_llibres()`                 | 2.7, 2.8              | SELECT, JOIN y objetos Libro.                                                         |
| `cercar()`                          | 2.7, 2.8; 2.1 parcial | Búsqueda con LIKE y parámetros; objetos Libro.                                        |
| `alta_soci()`                       | 2.6, 2.7              | INSERT y devolución de objeto Socio.                                                  |
| `prestar()`                         | 2.6, 2.7, 2.10        | Descuento de stock y registro de préstamo en una transacción.                         |
| `retornar()`                        | 2.6, 2.7, 2.10        | Registro de devolución y reposición en una transacción.                               |
| `db.consulta()`, `db.transaccion()` | 2.9, 2.10             | Liberación de recursos, commit y rollback.                                            |
| `main.py`                           | 2.6–2.10              | Integración del repositorio en FastAPI y comprobaciones de casos válidos e inválidos. |

Los criterios 2.1, 2.2 y 2.11 (comparación de conectores, motores y procedimientos almacenados) no se desarrollan por completo en las cinco funciones de esta actividad.

## Comprobaciones y captura

`main.py` crea registros temporales, comprueba los casos correctos e incorrectos y los elimina mediante `finally` cuando se han creado los registros iniciales, sin modificar los registros anteriores. Los contadores AUTO_INCREMENT pueden avanzar. Ejecutar sobre una base de prácticas.

La captura solicitada se debe realizar después de ejecutar `python main.py` contra MySQL en el equipo de clase. No se incluye una captura simulada ni archivos de pruebas adicionales.
