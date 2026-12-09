"""Creación de tablas y carga de datos de ejemplo (simulados)."""
import json

from .conexion import ejecutar, ejecutar_varios, consultar
from .ejemplos_pd import EJEMPLOS_PD

TABLAS = [
    """CREATE TABLE IF NOT EXISTS proyectos(
           id INTEGER PRIMARY KEY, nombre TEXT UNIQUE,
           modo TEXT DEFAULT 'CPM', plazo REAL DEFAULT 10)""",
    """CREATE TABLE IF NOT EXISTS actividades(
           id INTEGER PRIMARY KEY, proyecto_id INTEGER,
           codigo TEXT, nombre TEXT, predecesoras TEXT,
           duracion REAL, a REAL, m REAL, b REAL, real REAL,
           FOREIGN KEY(proyecto_id) REFERENCES proyectos(id))""",
    """CREATE TABLE IF NOT EXISTS productos(
           id INTEGER PRIMARY KEY, nombre TEXT, demanda REAL, costo REAL, pedido REAL,
           mantenimiento REAL, plazo REAL, desv_diaria REAL, stock REAL)""",
    """CREATE TABLE IF NOT EXISTS config(
           clave TEXT PRIMARY KEY, valor REAL)""",
    """CREATE TABLE IF NOT EXISTS decisiones(
           id INTEGER PRIMARY KEY, nombre TEXT UNIQUE, tipo TEXT,
           alpha REAL, estados TEXT, matriz TEXT, probs TEXT)""",
    """CREATE TABLE IF NOT EXISTS colas(
           id INTEGER PRIMARY KEY, nombre TEXT UNIQUE, modelo TEXT,
           lam REAL, mu REAL, servidores INTEGER, sigma REAL, poblacion INTEGER,
           unidad TEXT, cs REAL, cw REAL, horas REAL)""",
    """CREATE TABLE IF NOT EXISTS pronosticos(
           id INTEGER PRIMARY KEY, nombre TEXT UNIQUE, metodo TEXT,
           serie TEXT, tabla TEXT, params TEXT)""",
    """CREATE TABLE IF NOT EXISTS prog_dinamica(
           id INTEGER PRIMARY KEY, nombre TEXT UNIQUE, modelo TEXT, datos TEXT)""",
]

ACTIVIDADES_EJEMPLO = [
    ("A", "Diseñar la distribución", "", 3),
    ("B", "Despejar y preparar el área", "A", 2),
    ("C", "Adquirir estanterías y señalización", "A", 4),
    ("D", "Instalar estanterías", "B,C", 3),
    ("E", "Organizar y etiquetar productos", "D", 2),
    ("F", "Verificar seguridad y distribución", "E", 1),
]

PRODUCTOS_EJEMPLO = [
    ("Laptop de oficina", 600, 2200, 80, 220, 5, 2, 30),
    ("Impresora multifuncional", 480, 750, 60, 75, 4, 1.5, 25),
    ("Teclado y mouse", 1200, 85, 35, 8.5, 3, 4, 60),
]


# (nombre, modelo, λ, μ, servidores, σ, población, unidad, Cs, Cw, horas)
COLAS_EJEMPLO = [
    ("Caja de la tienda (ejemplo simulado)", "M/M/s", 18, 10, 2, 0, 10, "hora", 12, 20, 10),
    ("Ejercicio 1 - Cajero automático M/M/1", "M/M/1", 10, 12, 1, 0, 10, "hora", 0, 0, 8),
    ("Ejercicio 2 - Tienda por departamentos M/M/s", "M/M/s", 1.84, 0.62, 4, 0, 10, "hora", 0, 0, 8),
]


_P = {"horizonte": 3, "pesos": "1,2,3", "alpha": 0.2}
_SERIE_BASE = [["1", 100], ["2", 110], ["3", 120], ["4", 130]]
_TABLA_CLASE = {"anios": ["2018", "2019", "2020"],
                "filas": [["1", 26000, 44000, 58000], ["2", 35500, 51000, 65000],
                          ["3", 35000, 46000, 60000], ["4", 34000, 49000, 69000]]}
_TABLA_TV = {"anios": ["Año 1", "Año 2", "Año 3", "Año 4"],
             "filas": [["1", 4.8, 5.8, 6.0, 6.3], ["2", 4.1, 5.2, 5.6, 5.9],
                       ["3", 6.0, 6.8, 7.5, 8.0], ["4", 6.5, 7.4, 7.8, 8.4]]}
_NAFTA = [[str(i + 1), v] for i, v in enumerate([17, 21, 19, 23, 18, 16, 20, 18, 22, 20, 15, 22])]
_COMEX = [[str(a), v] for a, v in zip(range(2015, 2021), [220000, 330000, 350000, 410000, 440000, 450000])]

# (nombre, método, serie, tabla, parámetros)
PRONOSTICOS_EJEMPLO = [
    ("Comex S.A. - semipromedios, datos pares", "Semipromedios", _COMEX, _TABLA_CLASE, {**_P, "horizonte": 1}),
    ("Comex S.A. - semipromedios, datos impares", "Semipromedios", _COMEX[1:], _TABLA_CLASE,
     {**_P, "horizonte": 1}),
    ("Ventas H/H - mínimos cuadrados", "Mínimos cuadrados",
     [[str(a), v] for a, v in zip(range(2012, 2017), [260, 275, 280, 285, 305])], _TABLA_CLASE, _P),
    ("Ventas trimestrales - estacional (ejercicio de clase)", "Estacional", _SERIE_BASE, _TABLA_CLASE,
     {**_P, "variante": "Índice simple (Xi / Xg)"}),
    ("Televisores - estacional (razón al promedio móvil)", "Estacional", _SERIE_BASE, _TABLA_TV,
     {**_P, "variante": "Razón al promedio móvil centrado"}),
    ("Nafta semanal (miles de litros) - promedio móvil", "Promedio móvil", _NAFTA, _TABLA_CLASE,
     {**_P, "orden": 3}),
    ("Nafta semanal (miles de litros) - suavización exponencial", "Suavización exponencial", _NAFTA,
     _TABLA_CLASE, _P),
]


def inicializar_base_datos():
    """Crea las tablas y, si la base está vacía, carga los datos de ejemplo."""
    for sql in TABLAS:
        ejecutar(sql)
    if consultar("SELECT COUNT(*) n FROM proyectos").n[0] == 0:
        _cargar_datos_ejemplo()
    if consultar("SELECT COUNT(*) n FROM colas").n[0] == 0:
        ejecutar_varios("INSERT INTO colas(nombre,modelo,lam,mu,servidores,sigma,poblacion,unidad,cs,cw,horas) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?)", COLAS_EJEMPLO)
    if consultar("SELECT COUNT(*) n FROM pronosticos").n[0] == 0:
        ejecutar_varios("INSERT INTO pronosticos(nombre,metodo,serie,tabla,params) VALUES(?,?,?,?,?)",
                        [(n, m, json.dumps(se), json.dumps(ta), json.dumps(pa))
                         for n, m, se, ta, pa in PRONOSTICOS_EJEMPLO])
    if consultar("SELECT COUNT(*) n FROM prog_dinamica").n[0] == 0:
        ejecutar_varios("INSERT INTO prog_dinamica(nombre,modelo,datos) VALUES(?,?,?)",
                        [(n, m, json.dumps(d)) for n, m, d in EJEMPLOS_PD])


def _cargar_datos_ejemplo():
    pid = ejecutar("INSERT INTO proyectos(nombre,modo,plazo) VALUES('Reorganización del almacén','CPM',13)")
    ejecutar_varios(
        "INSERT INTO actividades(proyecto_id,codigo,nombre,predecesoras,duracion,a,m,b) VALUES(?,?,?,?,?,?,?,?)",
        [(pid, c, n, p, d, max(d - 1, 0), d, d + 1) for c, n, p, d in ACTIVIDADES_EJEMPLO])
    ejecutar_varios(
        "INSERT INTO productos(nombre,demanda,costo,pedido,mantenimiento,plazo,desv_diaria,stock) VALUES(?,?,?,?,?,?,?,?)",
        PRODUCTOS_EJEMPLO)
    ejecutar_varios("INSERT INTO config VALUES(?,?)", [("dias", 300), ("z", 1.65)])
    ejecutar(
        "INSERT INTO decisiones(nombre,tipo,alpha,estados,matriz,probs) VALUES(?,?,?,?,?,?)",
        ("Selección de proveedor (ejemplo simulado)", "Costos", 0.5,
         "Demanda baja,Demanda media,Demanda alta",
         json.dumps({"Proveedor A": [100, 120, 150], "Proveedor B": [110, 115, 130], "Proveedor C": [105, 125, 140]}),
         json.dumps([0.3, 0.5, 0.2])))
