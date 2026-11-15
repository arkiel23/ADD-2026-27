import mysql.connector

class Llibre:
    def __init__(self, id, titol, any_pub, disponibles, autor):
        self.id = id
        self.titol = titol
        self.any_pub = any_pub
        self.disponibles = disponibles
        self.autor = autor

class SociAmbRetard:
    def __init__(self, id, nom, prestecs_pendents, dies_maxims):
        self.id = id
        self.nom = nom
        self.prestecs_pendents = prestecs_pendents
        self.dies_maxims = dies_maxims

class LlibrePopular:
    def __init__(self, id, titol, total_prestecs):
        self.id = id
        self.titol = titol
        self.total_prestecs = total_prestecs

def llibres_de_autor(cn, nom):
    # JOIN: relaciona los libros con sus autores para buscar por nombre.
    cursor = cn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT l.id, l.titol, l.any_pub, l.disponibles, a.nom AS autor
            FROM llibre l
            JOIN autor a ON a.id = l.autor_id
            WHERE a.nom = %s
            ORDER BY l.titol
        """, (nom,))

        libros = []
        for fila in cursor.fetchall():
            libro = Llibre(fila["id"], fila["titol"], fila["any_pub"],
                          fila["disponibles"], fila["autor"])
            libros.append(libro)
        return libros
    finally:
        cursor.close()

def socis_amb_retard(cn, dies):
    # JOIN: relaciona los prestamos con los socios para saber quien tiene retrasos.
    cursor = cn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT s.id, s.nom, COUNT(p.id) AS prestecs_pendents,
                   MAX(DATEDIFF(CURDATE(), p.data_prestec)) AS dies_maxims
            FROM soci s
            JOIN prestec p ON p.soci_id = s.id
            WHERE p.data_retorn IS NULL
              AND DATEDIFF(CURDATE(), p.data_prestec) > %s
            GROUP BY s.id, s.nom
            ORDER BY dies_maxims DESC
        """, (dies,))

        socios = []
        for fila in cursor.fetchall():
            socio = SociAmbRetard(fila["id"], fila["nom"],
                                 fila["prestecs_pendents"], fila["dies_maxims"])
            socios.append(socio)
        return socios
    finally:
        cursor.close()

def top_llibres(cn, n):
    # JOIN: relaciona los prestamos con los libros para contar cuantos tiene cada uno.
    cursor = cn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT l.id, l.titol, COUNT(p.id) AS total_prestecs
            FROM llibre l
            JOIN prestec p ON p.llibre_id = l.id
            GROUP BY l.id, l.titol
            ORDER BY total_prestecs DESC, l.titol
            LIMIT %s
        """, (n,))

        libros = []
        for fila in cursor.fetchall():
            libro = LlibrePopular(fila["id"], fila["titol"], fila["total_prestecs"])
            libros.append(libro)
        return libros
    finally:
        cursor.close()

def llibres_esgotats(cn):
    # JOIN: relaciona los libros con los autores para mostrar el nombre del autor.
    cursor = cn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT l.id, l.titol, l.any_pub, l.disponibles, a.nom AS autor
            FROM llibre l
            JOIN autor a ON a.id = l.autor_id
            WHERE l.disponibles = %s
            ORDER BY l.titol
        """, (0,))

        libros = []
        for fila in cursor.fetchall():
            libro = Llibre(fila["id"], fila["titol"], fila["any_pub"],
                          fila["disponibles"], fila["autor"])
            libros.append(libro)
        return libros
    finally:
        cursor.close()

if __name__ == "__main__":
    cn = mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="alumne",
        password="123456",
        database="biblioteca"
    )
    try:
        print("LIBROS DE MERCÈ RODOREDA")
        for libro in llibres_de_autor(cn, "Mercè Rodoreda"):
            print("-", libro.titol, "| Autor:", libro.autor)

        print("\nSOCIOS CON MAS DE 7 DIAS DE RETRASO")
        for socio in socis_amb_retard(cn, 7):
            print("-", socio.nom, "| Prestamos pendientes:", socio.prestecs_pendents,
                  "| Dias:", socio.dies_maxims)

        print("\nLOS 3 LIBROS MAS PRESTADOS")
        for libro in top_llibres(cn, 3):
            print("-", libro.titol, "| Veces prestado:", libro.total_prestecs)

        print("\nLIBROS AGOTADOS")
        for libro in llibres_esgotats(cn):
            print("-", libro.titol, "| Autor:", libro.autor)
    finally:
        cn.close()