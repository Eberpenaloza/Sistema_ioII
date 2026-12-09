"""Modelos y casos de ejemplo de Programación dinámica (tomados de las diapositivas y ejercicios de clase)."""
import copy

M_RUTA = "Ruta más corta"
M_MOCHILA = "Mochila (carga de un barco)"
M_ASIGNACION = "Asignación de recursos"
M_FUERZA = "Fuerza laboral"
M_REPOSICION = "Reposición de equipo"
M_FRACASO = "Asignación con probabilidad de fracaso"
M_LECHE = "Reparto con demanda aleatoria"
M_URNA = "Sorteo con urna"
M_APUESTA = "Apuesta para alcanzar una meta"
M_MARKOV = "Decisión markoviana (horizonte finito)"

TIPOS = {
    "Determinística": [M_RUTA, M_MOCHILA, M_ASIGNACION, M_FUERZA, M_REPOSICION],
    "Probabilística": [M_FRACASO, M_LECHE, M_URNA, M_APUESTA, M_MARKOV],
}
TODOS_LOS_MODELOS = [m for ms in TIPOS.values() for m in ms]

_ARCOS_SLIDE = [["1", "2", 7], ["1", "3", 8], ["1", "4", 5], ["2", "5", 12], ["3", "5", 8], ["3", "6", 9],
                ["4", "5", 7], ["4", "6", 13], ["5", "7", 9], ["6", "7", 6]]
_ARCOS_TAREA = [["1", "2", 5], ["1", "3", 9], ["1", "4", 8], ["2", "5", 10], ["2", "6", 17], ["3", "5", 4],
                ["3", "6", 10], ["4", "5", 9], ["4", "6", 9], ["5", "7", 8], ["6", "7", 9]]
_NY, _CO, _NA, _LO, _KC, _OM, _DA, _DE, _SA, _LA = ("Nueva York", "Columbus", "Nashville", "Louisville",
                                                      "Kansas City", "Omaha", "Dallas", "Denver", "San Antonio",
                                                      "Los Ángeles")
_ARCOS_JOE = [[_NY, _CO, 550], [_NY, _NA, 900], [_NY, _LO, 770],
              [_CO, _KC, 680], [_CO, _OM, 790], [_CO, _DA, 1050],
              [_NA, _KC, 580], [_NA, _OM, 760], [_NA, _DA, 660],
              [_LO, _KC, 510], [_LO, _OM, 700], [_LO, _DA, 830],
              [_KC, _DE, 610], [_KC, _SA, 790], [_OM, _DE, 540], [_OM, _SA, 940],
              [_DA, _DE, 790], [_DA, _SA, 270], [_DE, _LA, 1030], [_SA, _LA, 1390]]
_ARCOS_OT = [["O", "A", 2], ["O", "B", 5], ["O", "C", 4], ["A", "B", 2], ["A", "D", 7], ["B", "C", 1],
             ["B", "D", 4], ["B", "E", 3], ["C", "E", 4], ["D", "E", 1], ["D", "T", 5], ["E", "T", 7]]

_REPOSICION = [[0, 20000, 200, None], [1, 19000, 600, 80000], [2, 18500, 1200, 60000], [3, 17200, 1500, 50000],
               [4, 15500, 1700, 30000], [5, 14000, 1800, 10000], [6, 12200, 2200, 5000]]

_MARKOV = {"estados": ["Bajo", "Medio", "Alto"], "acciones": ["Sin publicidad", "Con publicidad"],
           "costos_accion": [0, 1000], "beneficio": [600, 1300, 1900], "venta": [2000, 2500, 3000],
           "matrices": {"Sin publicidad": [[0.70, 0.20, 0.10], [0.20, 0.60, 0.20], [0.10, 0.30, 0.60]],
                        "Con publicidad": [[0.30, 0.55, 0.15], [0.15, 0.30, 0.55], [0.00, 0.20, 0.80]]},
           "anios": 3, "tasa": 0.15, "inicial": "Medio"}

# (nombre, modelo, datos)
EJEMPLOS_PD = [
    ("Ruta más corta - 7 nodos (diapositiva)", M_RUTA,
     {"arcos": _ARCOS_SLIDE, "origen": "1", "destino": "7", "objetivo": "min"}),
    ("Ruta más corta - Tarea 1 (diapositiva)", M_RUTA,
     {"arcos": _ARCOS_TAREA, "origen": "1", "destino": "7", "objetivo": "min"}),
    ("Ruta más corta - Joe Cougar (Nueva York a Los Ángeles)", M_RUTA,
     {"arcos": _ARCOS_JOE, "origen": _NY, "destino": _LA, "objetivo": "min"}),
    ("Ruta más corta - red O a T", M_RUTA,
     {"arcos": _ARCOS_OT, "origen": "O", "destino": "T", "objetivo": "min"}),
    ("Mochila - barco de 4 toneladas", M_MOCHILA,
     {"capacidad": 4, "articulos": [["Artículo 1", 2, 31, 0], ["Artículo 2", 3, 47, 0],
                                    ["Artículo 3", 1, 14, 0]]}),
    ("Asignación de 3 personas a 3 tareas", M_ASIGNACION,
     {"total": 3, "max_unidades": 2, "objetivo": "max", "usar_todo": False,
      "tareas": [["Tarea A", 0, 3, 8], ["Tarea B", 0, 4, 5], ["Tarea C", 0, 5, 7]]}),
    ("Fuerza laboral - 5 semanas", M_FUERZA,
     {"req": [5, 7, 8, 4, 6], "c_exceso": 300, "c_fijo": 400, "c_var": 200, "inicial": 0}),
    ("Reposición de equipo - 4 años", M_REPOSICION,
     {"horizonte": 4, "edad": 3, "costo_nueva": 100000, "edad_max": 6, "tabla": _REPOSICION}),
    ("Científicos - 3 equipos (diapositiva)", M_FRACASO,
     {"total": 2, "max_unidades": 2,
      "tareas": [["Equipo A", 0.40, 0.20, 0.15], ["Equipo B", 0.60, 0.40, 0.20], ["Equipo C", 0.80, 0.50, 0.30]]}),
    ("Científicos - 4 equipos (ejercicio 3)", M_FRACASO,
     {"total": 2, "max_unidades": 2,
      "tareas": [["Equipo 1", 0.60, 0.45, 0.30], ["Equipo 2", 0.40, 0.25, 0.15],
                 ["Equipo 3", 0.80, 0.50, 0.25], ["Equipo 4", 0.70, 0.45, 0.20]]}),
    ("Repartidor de leche (diapositiva)", M_LECHE,
     {"galones": 6, "precio": 2, "costo": 1, "recuperacion": 0.5,
      "clientes": ["Cliente 1", "Cliente 2", "Cliente 3"],
      "filas": [[0, 0, 0, 0], [1, 0.60, 0.50, 0.40], [2, 0.00, 0.10, 0.30], [3, 0.40, 0.40, 0.30]]}),
    ("Sorteo con urna (ejercicio 1)", M_URNA, {"verdes": 4, "rojas": 1, "premio": 160, "factor": 1.5}),
    ("Apostador con meta (ejercicio 4)", M_APUESTA,
     {"unidad": 20000, "capital": 40000, "ganancia": 100000, "jugadas": 3, "p": 0.4, "apuesta_min": 0}),
    ("Publicidad de la oficina de ropa (ejercicio 7)", M_MARKOV, _MARKOV),
]

DEFECTO = {}
for _n, _m, _d in EJEMPLOS_PD:
    DEFECTO.setdefault(_m, _d)


def datos_por_defecto(modelo):
    """Copia del primer ejemplo del modelo, para un caso nuevo."""
    return copy.deepcopy(DEFECTO[modelo])
