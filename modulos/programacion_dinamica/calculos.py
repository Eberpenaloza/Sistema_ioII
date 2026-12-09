"""Cálculos de programación dinámica (recursividad hacia atrás).

Todos los modelos siguen el mismo esquema de las diapositivas: se resuelve desde la última etapa hacia la
primera (fase de análisis) y luego se recorre desde la etapa 1 siguiendo las decisiones óptimas (fase de
decisión). Cada función devuelve las tablas por etapa, el valor óptimo y la política óptima.
"""
from collections import defaultdict, deque

TOL = 1e-9
MAX_ALTERNATIVAS = 20


class DatosInvalidos(ValueError):
    """Se lanza cuando los datos del caso no permiten resolver el modelo."""


def _igual(a, b):
    return abs(a - b) <= TOL * max(1.0, abs(a), abs(b))


def _mejor(opciones, objetivo):
    """De un dict {decisión: valor} devuelve (mejor valor, [decisiones empatadas])."""
    validas = {k: v for k, v in opciones.items() if v is not None}
    if not validas:
        return None, []
    mejor = (max if objetivo == "max" else min)(validas.values())
    return mejor, [k for k, v in validas.items() if _igual(v, mejor)]


def _alternativas(inicio, siguientes, limite=MAX_ALTERNATIVAS):
    """Enumera todas las políticas óptimas (por empates). `siguientes(estado)` -> [(decisión, nuevo estado)];
    un nuevo estado None indica el fin del recorrido."""
    salida = []

    def recorrer(estado, camino):
        if len(salida) >= limite:
            return
        opciones = siguientes(estado)
        if not opciones:
            salida.append(camino)
            return
        for decision, nuevo in opciones:
            recorrer(nuevo, camino + [decision])

    recorrer(inicio, [])
    return salida


# =============================================================== Asignación de recursos (motor común)
def asignar_recursos(etapas, total, objetivo="max", combina="suma", usar_todo=False):
    """Motor para mochila, asignación de personas, científicos y reparto con demanda aleatoria.

    etapas: lista de dicts {nombre, peso (consumo de estado por unidad), retornos: [valor de x=0, 1, 2...]}.
    Estado: recurso aún disponible. f_n(s, x) = r_n(x) + f*_{n+1}(s - peso·x)  (o producto si combina='producto').
    usar_todo: si es True el recurso debe quedar totalmente asignado al final.
    """
    n_etapas = len(etapas)
    if n_etapas == 0:
        raise DatosInvalidos("Agregue al menos una etapa.")
    total = int(total)
    if total < 0:
        raise DatosInvalidos("El recurso total no puede ser negativo.")
    for e in etapas:
        if int(e["peso"]) <= 0:
            raise DatosInvalidos(f"El peso de «{e['nombre']}» debe ser un entero mayor que 0.")
    suma = combina == "suma"
    unir = (lambda r, f: r + f) if suma else (lambda r, f: r * f)

    siguiente = {s: (0.0 if suma else 1.0) for s in range(total + 1) if (not usar_todo or s == 0)}
    optimo = [None] * (n_etapas + 1)         # optimo[n][s] = (valor, [x óptimos])  (n = 1..N)
    detalle = [None] * (n_etapas + 1)        # detalle[n][s] = {x: valor}
    for n in range(n_etapas, 0, -1):
        e = etapas[n - 1]
        peso, retornos = int(e["peso"]), e["retornos"]
        optimo[n], detalle[n] = {}, {}
        for s in range(total + 1):
            opciones = {}
            for x in range(0, min(len(retornos) - 1, s // peso) + 1):
                resto = s - peso * x
                opciones[x] = unir(retornos[x], siguiente[resto]) if resto in siguiente else None
            valor, xs = _mejor(opciones, objetivo)
            if xs:
                optimo[n][s], detalle[n][s] = (valor, xs), opciones
        siguiente = {s: v[0] for s, v in optimo[n].items()}

    if total not in optimo[1]:
        raise DatosInvalidos("No hay forma de asignar todo el recurso con los límites indicados.")

    # Estados alcanzables hacia adelante desde el estado inicial (para mostrar solo los necesarios).
    alcanzables = [None] * (n_etapas + 2)
    alcanzables[1] = {total}
    for n in range(1, n_etapas + 1):
        peso = int(etapas[n - 1]["peso"])
        alcanzables[n + 1] = {s - peso * x for s in alcanzables[n] if s in optimo[n]
                              for x, v in detalle[n][s].items() if v is not None}

    tablas = []
    for n in range(n_etapas, 0, -1):
        estados = [total] if n == 1 else [s for s in sorted(optimo[n]) if (not usar_todo or s in alcanzables[n])]
        peso = int(etapas[n - 1]["peso"])
        xmax = min(len(etapas[n - 1]["retornos"]) - 1, max(estados) // peso)
        filas = [{"estado": s, "valores": detalle[n][s], "f": optimo[n][s][0], "x": optimo[n][s][1]}
                 for s in estados]
        tablas.append({"etapa": n, "nombre": etapas[n - 1]["nombre"], "columnas": list(range(xmax + 1)),
                       "filas": filas})

    def siguientes(estado):
        n, s = estado
        if n > n_etapas:
            return []
        return [(x, (n + 1, s - int(etapas[n - 1]["peso"]) * x)) for x in optimo[n][s][1]]

    plan = _alternativas((1, total), siguientes)
    principal = plan[0]
    usado = sum(int(etapas[i]["peso"]) * x for i, x in enumerate(principal))
    return {"valor": optimo[1][total][0], "tablas": tablas, "plan": principal, "alternativas": plan,
            "usado": usado, "sobrante": total - usado}


def mochila(articulos, capacidad):
    """articulos: [(nombre, peso, valor unitario, máx. unidades o 0 si no hay límite)]."""
    etapas = []
    for nombre, peso, valor, maximo in articulos:
        peso = int(round(peso))
        if peso <= 0:
            raise DatosInvalidos(f"El peso de «{nombre}» debe ser un entero mayor que 0.")
        tope = int(capacidad) // peso
        if maximo and int(maximo) > 0:
            tope = min(tope, int(maximo))
        etapas.append({"nombre": nombre, "peso": peso, "retornos": [valor * m for m in range(tope + 1)]})
    return asignar_recursos(etapas, int(capacidad), "max", "suma", False)


def asignacion_tareas(tareas, total, objetivo="max", usar_todo=False):
    """tareas: [(nombre, rendimiento con 0, 1, 2... unidades)]. Suma de rendimientos."""
    etapas = [{"nombre": n, "peso": 1, "retornos": list(r)} for n, r in tareas]
    return asignar_recursos(etapas, int(total), objetivo, "suma", usar_todo)


def asignacion_fracaso(equipos, total):
    """equipos: [(nombre, prob. de fracaso con 0, 1, 2... científicos)]. Minimiza el producto de probabilidades."""
    etapas = [{"nombre": n, "peso": 1, "retornos": list(p)} for n, p in equipos]
    return asignar_recursos(etapas, int(total), "min", "producto", False)


def reparto_demanda(demandas, probs, galones, precio, salvamento):
    """Reparto de un recurso entre clientes con demanda aleatoria (problema del repartidor de leche).

    demandas: [d1, d2, ...]; probs: lista por cliente con la probabilidad de cada demanda.
    Ingreso esperado de enviar x unidades a un cliente: Σ p(d)·[precio·min(x,d) + salvamento·máx(x−d, 0)].
    """
    etapas, tablas_i = [], []
    for c, (nombre, p) in enumerate(probs):
        if abs(sum(p) - 1) > 1e-6:
            raise DatosInvalidos(f"Las probabilidades de «{nombre}» suman {sum(p):.4f}; deben sumar 1.")
        validas = [d for d, pi in zip(demandas, p) if pi > 0]
        tope = int(max(validas)) if validas else 0
        ingresos = [sum(pi * (precio * min(x, d) + salvamento * max(x - d, 0)) for d, pi in zip(demandas, p))
                    for x in range(tope + 1)]
        etapas.append({"nombre": nombre, "peso": 1, "retornos": ingresos})
        tablas_i.append((nombre, ingresos))
    r = asignar_recursos(etapas, int(galones), "max", "suma", True)
    r["ingresos_esperados"] = tablas_i
    return r


# =============================================================== Ruta más corta
def ruta_mas_corta(arcos, origen, destino, objetivo="min"):
    """arcos: [(desde, hasta, distancia)] de una red dirigida sin ciclos. Recursividad hacia atrás."""
    origen, destino = str(origen), str(destino)
    ady = defaultdict(dict)
    for i, j, d in arcos:
        ady[str(i)][str(j)] = float(d)
    nodos = set(ady) | {j for v in ady.values() for j in v}
    if origen not in nodos or destino not in nodos:
        raise DatosInvalidos("El origen y el destino deben aparecer en la lista de arcos.")
    if origen == destino:
        raise DatosInvalidos("El origen y el destino deben ser distintos.")

    def alcanzados(inicio, vecinos):
        visto, pila = {inicio}, [inicio]
        while pila:
            for v in vecinos(pila.pop()):
                if v not in visto:
                    visto.add(v)
                    pila.append(v)
        return visto
    inversa = defaultdict(set)
    for i in ady:
        for j in ady[i]:
            inversa[j].add(i)
    utiles = alcanzados(origen, lambda u: ady[u]) & alcanzados(destino, lambda u: inversa[u])
    if destino not in utiles:
        raise DatosInvalidos("No existe ningún camino del origen al destino.")

    # Orden topológico (y detección de ciclos) sobre los nodos útiles.
    grado = {u: 0 for u in utiles}
    for i in utiles:
        for j in ady[i]:
            if j in utiles:
                grado[j] += 1
    cola, orden = deque(u for u in utiles if grado[u] == 0), []
    while cola:
        u = cola.popleft()
        orden.append(u)
        for j in ady[u]:
            if j in utiles:
                grado[j] -= 1
                if grado[j] == 0:
                    cola.append(j)
    if len(orden) != len(utiles):
        raise DatosInvalidos("La red tiene ciclos; la recursividad por etapas requiere una red sin ciclos.")

    capa = {u: 0 for u in utiles}                      # etapa = camino más largo (en arcos) desde el origen
    for u in orden:
        for j in ady[u]:
            if j in utiles:
                capa[j] = max(capa[j], capa[u] + 1)

    f, opt = {destino: 0.0}, {}
    for u in reversed(orden):
        if u == destino:
            continue
        opciones = {j: d + f[j] for j, d in ady[u].items() if j in utiles}
        f[u], opt[u] = _mejor(opciones, objetivo)

    tablas = []
    for k in range(capa[destino], 0, -1):
        filas_nodos = sorted((u for u in utiles if capa[u] == k - 1 and u != destino), key=orden.index)
        if not filas_nodos:
            continue
        cols = sorted({j for u in filas_nodos for j in ady[u] if j in utiles}, key=orden.index)
        filas = [{"nodo": u, "valores": {j: ady[u][j] + f[j] for j in ady[u] if j in utiles},
                  "distancias": {j: ady[u][j] for j in ady[u] if j in utiles}, "f": f[u], "x": opt[u]}
                 for u in filas_nodos]
        tablas.append({"etapa": k, "columnas": cols, "filas": filas})

    rutas = _alternativas(origen, lambda u: [] if u == destino else [(j, j) for j in opt[u]])
    rutas = [[origen] + r for r in rutas]
    return {"valor": f[origen], "ruta": rutas[0], "alternativas": rutas, "tablas": tablas,
            "capas": capa, "orden": orden}


# =============================================================== Fuerza laboral
def fuerza_laboral(req, c_exceso, c_fijo, c_var, inicial=0):
    """Plan de contratación. Estado: trabajadores de la semana anterior; decisión: trabajadores de la semana.

    Costo = c_exceso·(x − r) + [c_fijo + c_var·(x − s) si x > s]. Se limita x a ≤ máx(r_n, ..., r_N), que es
    el criterio de las diapositivas (conservar más personal que el requerido en el futuro nunca conviene).
    """
    req = [int(r) for r in req]
    n_etapas = len(req)
    if n_etapas == 0:
        raise DatosInvalidos("Ingrese los requerimientos semanales.")
    futuro = [max(req[n:]) for n in range(n_etapas)]
    rangos = [range(req[n], futuro[n] + 1) for n in range(n_etapas)]

    def costo(n, s, x):
        c = c_exceso * (x - req[n])
        if x > s:
            c += c_fijo + c_var * (x - s)
        return c

    estados = [{int(inicial)}] + [set(rangos[n]) for n in range(n_etapas - 1)]
    optimo, detalle = [None] * n_etapas, [None] * n_etapas
    siguiente = {}
    for n in range(n_etapas - 1, -1, -1):
        optimo[n], detalle[n] = {}, {}
        for s in sorted(estados[n]):
            opciones = {x: costo(n, s, x) + (siguiente[x] if n < n_etapas - 1 else 0.0) for x in rangos[n]}
            valor, xs = _mejor(opciones, "min")
            optimo[n][s], detalle[n][s] = (valor, xs), opciones
        siguiente = {s: v[0] for s, v in optimo[n].items()}

    tablas = [{"etapa": n + 1, "requerido": req[n], "columnas": list(rangos[n]),
               "filas": [{"estado": s, "valores": detalle[n][s], "f": optimo[n][s][0], "x": optimo[n][s][1]}
                         for s in sorted(estados[n])]} for n in range(n_etapas - 1, -1, -1)]

    def siguientes(e):
        n, s = e
        return [] if n == n_etapas else [(x, (n + 1, x)) for x in optimo[n][s][1]]

    planes = _alternativas((0, int(inicial)), siguientes)
    plan = planes[0]
    desglose, previo = [], int(inicial)
    for n, x in enumerate(plan):
        exceso = c_exceso * (x - req[n])
        contrato = c_fijo + c_var * (x - previo) if x > previo else 0.0
        desglose.append({"Semana": n + 1, "Requeridos": req[n], "Contratados (plantilla)": x,
                         "Costo de exceso": exceso, "Costo de contratación": contrato,
                         "Costo semana": exceso + contrato})
        previo = x
    return {"valor": optimo[0][int(inicial)][0], "tablas": tablas, "plan": plan, "alternativas": planes,
            "desglose": desglose}


# =============================================================== Reposición de equipo
def reposicion_equipo(horizonte, edad_inicial, costo_nueva, edad_max, ingreso, operacion, recuperacion):
    """Conservar o reemplazar una máquina. ingreso/operacion/recuperacion: listas indexadas por la edad t.

    Conservar:  I(t) − C(t) + f_{n+1}(t+1)             (en la última etapa se vende: + R(t+1))
    Reemplazar: I(0) − C(0) + R(t) − costo + f_{n+1}(1) (en la última etapa se vende: + R(1))
    Una máquina con edad ≥ edad_max debe reemplazarse.
    """
    N, t0, M = int(horizonte), int(edad_inicial), int(edad_max)
    if N < 1 or t0 < 1:
        raise DatosInvalidos("El horizonte debe ser ≥ 1 y la edad inicial ≥ 1.")
    if M < 1 or max(M, t0) >= len(ingreso) or any(v is None for v in recuperacion[1:M + 1]):
        raise DatosInvalidos("La tabla debe tener ingreso, costo de operación y valor de recuperación "
                             "desde la edad 0 hasta la edad máxima.")
    if t0 > M:
        raise DatosInvalidos("La edad inicial no puede superar la edad máxima.")
    memo = {}

    def opciones(n, t):
        o = {}
        if t < M:
            o["C"] = ingreso[t] - operacion[t] + (recuperacion[t + 1] if n == N else valor(n + 1, t + 1)[0])
        o["R"] = (ingreso[0] - operacion[0] + recuperacion[t] - costo_nueva
                  + (recuperacion[1] if n == N else valor(n + 1, 1)[0]))
        return o

    def valor(n, t):
        if (n, t) not in memo:
            memo[(n, t)] = _mejor(opciones(n, t), "max")
        return memo[(n, t)]

    valor(1, t0)
    alcanzables = {1: {t0}}
    for n in range(1, N):
        alcanzables[n + 1] = {(t + 1 if d == "C" else 1) for t in alcanzables[n] for d in valor(n, t)[1]}
    tablas = []
    for n in range(N, 0, -1):
        filas = []
        for t in sorted(alcanzables[n]):
            v, ds = valor(n, t)
            filas.append({"edad": t, "valores": opciones(n, t), "f": v, "x": ds})
        tablas.append({"etapa": n, "filas": filas})

    def siguientes(e):
        n, t = e
        return [] if n > N else [(d, (n + 1, t + 1 if d == "C" else 1)) for d in valor(n, t)[1]]

    planes = _alternativas((1, t0), siguientes)
    return {"valor": valor(1, t0)[0], "tablas": tablas, "plan": planes[0], "alternativas": planes}


# =============================================================== Programación dinámica probabilística
def sorteo_urna(verdes, rojas, premio, factor=1.5):
    """Juego de la urna: con una bola verde el dinero se multiplica por `factor`; con una roja se pierde todo.
    Las bolas extraídas no se reponen. V(m, g, r) = máx{ m ; g/(g+r) · V(factor·m, g−1, r) }."""
    verdes, rojas = int(verdes), int(rojas)
    if verdes < 0 or rojas < 0 or verdes + rojas == 0:
        raise DatosInvalidos("La urna debe tener al menos una bola.")
    filas = []
    for k in range(verdes, -1, -1):                      # k = verdes que ya salieron
        g = verdes - k
        dinero = premio * factor ** k

        def valor(gg, m):
            if gg == 0:
                return m
            return max(m, gg / (gg + rojas) * valor(gg - 1, m * factor))
        total = g + rojas
        continuar = g / total * valor(g - 1, dinero * factor) if g > 0 else 0.0
        mejor = max(dinero, continuar)
        decision = "Indiferente" if g > 0 and _igual(dinero, continuar) else ("Desistir" if dinero >= continuar else "Continuar")
        filas.append({"k": k, "verdes": g, "bolas": total, "dinero": dinero, "p_verde": g / total,
                      "detener": dinero, "continuar": continuar, "f": mejor, "decision": decision})
    filas.reverse()                                      # de la primera decisión a la última
    # Camino esperado: se continúa mientras la decisión sea continuar o indiferente (se informa la primera)
    return {"valor": filas[0]["f"], "filas": filas, "factor": factor}


def apuesta_meta(unidades, meta, jugadas, p, capital, apuesta_min=0):
    """Maximiza la probabilidad de llegar a `meta` unidades en `jugadas` juegos (ganar o perder lo apostado).

    Estado: fortuna (en unidades). f_n(s) = máx_b { p·f_{n+1}(s+b) + (1−p)·f_{n+1}(s−b) }, mín ≤ b ≤ s
    (si la fortuna es menor que la apuesta mínima ya no se puede apostar).
    f_{N+1}(s) = 1 si s ≥ meta, y 0 en caso contrario.
    """
    unidades, meta, N, capital = float(unidades), int(meta), int(jugadas), int(capital)
    if not 0 < p < 1:
        raise DatosInvalidos("La probabilidad de ganar debe estar entre 0 y 1.")
    if N < 1 or capital < 0 or meta < 1:
        raise DatosInvalidos("Revise las jugadas, el capital y la meta.")
    tope = max(meta, capital)
    if tope > 400:
        raise DatosInvalidos("La meta es demasiado grande en unidades; use una unidad de apuesta mayor.")
    final = {s: (1.0 if s >= meta else 0.0) for s in range(tope + 1)}
    optimo, detalle = [None] * (N + 1), [None] * (N + 1)
    siguiente = final
    for n in range(N, 0, -1):
        optimo[n], detalle[n] = {}, {}
        for s in range(tope + 1):
            apuestas = range(int(apuesta_min), s + 1) if s >= int(apuesta_min) else [0]
            op = {b: p * siguiente[min(s + b, tope)] + (1 - p) * siguiente[s - b] for b in apuestas}
            optimo[n][s] = _mejor(op, "max")
            detalle[n][s] = op
        siguiente = {s: v[0] for s, v in optimo[n].items()}
    alcanzables = {1: {min(capital, tope)}}
    for n in range(1, N):
        alcanzables[n + 1] = {min(s + b, tope) if g else s - b for s in alcanzables[n]
                              for b in optimo[n][s][1] for g in (True, False)}
    tablas = []
    for n in range(N, 0, -1):
        estados = sorted(alcanzables[n])
        tablas.append({"etapa": n, "columnas": list(range(max(estados) + 1)),
                       "filas": [{"estado": s, "valores": detalle[n][s], "f": optimo[n][s][0], "x": optimo[n][s][1]}
                                 for s in estados]})
    return {"valor": optimo[1][capital][0], "tablas": tablas, "primera_apuesta": optimo[1][capital][1],
            "meta": meta}


def decision_markov(estados, acciones, matrices, recompensa, terminal, anios, tasa, inicial, objetivo="max"):
    """Proceso de decisión markoviano de horizonte finito.

    matrices[a][i][j] = P(estado j | estado i, acción a); recompensa[i][a] = beneficio de la etapa;
    terminal[i] = valor al final del horizonte; α = 1/(1+tasa).
    f_n(i) = máx_a { r(i,a) + α · Σ_j P(j|i,a) · f_{n+1}(j) }.
    """
    m, k, N = len(estados), len(acciones), int(anios)
    for a in range(k):
        for i in range(m):
            if abs(sum(matrices[a][i]) - 1) > 1e-6:
                raise DatosInvalidos(f"La fila «{estados[i]}» de la acción «{acciones[a]}» suma "
                                     f"{sum(matrices[a][i]):.4f}; debe sumar 1.")
    alfa = 1.0 / (1.0 + tasa)
    siguiente = list(terminal)
    optimo = [None] * (N + 1)
    tablas = []
    for n in range(N, 0, -1):
        optimo[n], filas = {}, []
        for i in range(m):
            op = {a: recompensa[i][a] + alfa * sum(matrices[a][i][j] * siguiente[j] for j in range(m))
                  for a in range(k)}
            v, xs = _mejor(op, objetivo)
            optimo[n][i] = (v, xs)
            filas.append({"estado": i, "valores": op, "f": v, "x": xs})
        tablas.append({"etapa": n, "filas": filas})
        siguiente = [optimo[n][i][0] for i in range(m)]
    politica = [[optimo[n][i][1][0] for i in range(m)] for n in range(1, N + 1)]
    return {"valor": optimo[1][int(inicial)][0], "tablas": tablas, "politica": politica, "alfa": alfa}
