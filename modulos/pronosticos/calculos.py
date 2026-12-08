"""Cálculos de pronósticos de ventas.

Métodos de la sesión «Métodos de pronósticos de ventas»: semipromedios, mínimos cuadrados y estacional.
Métodos de «Pronósticos - Parte 1»: promedio móvil simple y ponderado, suavización exponencial y
medidas de error (ME, MAD, MSE, MAPE).
"""
import numpy as np

METODOS = ["Semipromedios", "Mínimos cuadrados", "Estacional", "Promedio móvil",
           "Promedio móvil ponderado", "Suavización exponencial"]
VARIANTES_ESTACIONAL = ["Índice simple (Xi / Xg)", "Razón al promedio móvil centrado"]


class DatosInsuficientes(ValueError):
    """Se lanza cuando la serie no tiene los datos que el método necesita."""


def _serie(y):
    y = np.asarray(y, dtype=float)
    if np.isnan(y).any():
        raise DatosInsuficientes("Hay valores vacíos en la serie.")
    return y


# ---------------------------------------------------------------- Semipromedios
def semipromedios(y, horizonte=1):
    """Yc = a + b·x  con  a = 2.º semipromedio y b = (a2 - a1) / (n/2).

    Con n par se divide la serie en dos mitades; con n impar el dato central se reparte
    mitad y mitad entre los dos grupos (divisor n/2 = 2.5 en el ejemplo de 5 años).
    x se cuenta desde el origen x = 0 de la diapositiva (primer dato de la 2.ª mitad si n es par,
    dato central si n es impar), de modo que el primer período pronosticado tiene x = n/2 + 0.5·(n impar).
    """
    y = _serie(y)
    n = len(y)
    if n < 2:
        raise DatosInsuficientes("Se necesitan al menos 2 observaciones.")
    mitad = n / 2
    if n % 2 == 0:
        suma1, suma2 = y[:n // 2].sum(), y[n // 2:].sum()
    else:
        medio = y[n // 2]
        suma1 = y[:n // 2].sum() + medio / 2
        suma2 = y[n // 2 + 1:].sum() + medio / 2
    a1, a2 = suma1 / mitad, suma2 / mitad
    b = (a2 - a1) / mitad
    x_hist = np.arange(n) - n // 2
    x_fut = np.arange(n, n + horizonte) - n // 2
    return {"a1": a1, "a2": a2, "a": a2, "b": b, "x_hist": x_hist, "x_fut": x_fut,
            "pronostico": a2 + b * x_fut}


# ---------------------------------------------------------------- Mínimos cuadrados
def minimos_cuadrados(y, horizonte=1):
    """Recta y = a + b·x con x = 1, 2, ..., n.

    b = (NΣxy - ΣxΣy) / (NΣx² - (Σx)²)   y   a = (Σy - bΣx) / N
    """
    y = _serie(y)
    n = len(y)
    if n < 2:
        raise DatosInsuficientes("Se necesitan al menos 2 observaciones.")
    x = np.arange(1, n + 1, dtype=float)
    sx, sy, sxy, sx2 = x.sum(), y.sum(), (x * y).sum(), (x ** 2).sum()
    b = (n * sxy - sx * sy) / (n * sx2 - sx ** 2)
    a = (sy - b * sx) / n
    ajuste = a + b * x
    ss_tot = ((y - y.mean()) ** 2).sum()
    r2 = 1 - ((y - ajuste) ** 2).sum() / ss_tot if ss_tot > 0 else 1.0
    x_fut = np.arange(n + 1, n + horizonte + 1, dtype=float)
    return {"a": a, "b": b, "r2": r2, "x": x, "x_fut": x_fut, "ajuste": ajuste,
            "pronostico": a + b * x_fut,
            "tabla": {"x": x, "y": y, "x²": x ** 2, "xy": x * y, "y²": y ** 2},
            "sumas": {"x": sx, "y": sy, "x²": sx2, "xy": sxy, "y²": (y ** 2).sum()}}


# ---------------------------------------------------------------- Estacional
def estacional(tabla, variante=VARIANTES_ESTACIONAL[0]):
    """Pronóstico del año siguiente con tendencia y estacionalidad.

    `tabla` tiene una fila por período del ciclo (trimestre, mes...) y una columna por año.
    1) índices estacionales  2) desestacionalizar (Y / I)  3) tendencia por mínimos cuadrados
    4) pronóstico = tendencia × índice.
    """
    tabla = np.asarray(tabla, dtype=float)
    if tabla.ndim != 2 or np.isnan(tabla).any():
        raise DatosInsuficientes("Complete todos los valores de la tabla.")
    m, anios = tabla.shape
    if m < 2 or anios < 2:
        raise DatosInsuficientes("Se necesitan al menos 2 períodos por ciclo y 2 años.")
    y = tabla.T.ravel()  # cronológico: año 1 (períodos 1..m), año 2, ...
    extra = {}
    if variante == VARIANTES_ESTACIONAL[0]:
        promedios = tabla.mean(axis=1)
        global_ = tabla.mean()
        indices = promedios / global_
        extra = {"Xi": promedios, "Xg": global_}
    else:
        indices, extra = _razon_promedio_movil(y, m)
    desest = y / np.tile(indices, anios)
    tendencia = minimos_cuadrados(desest, m)
    return {"indices": indices, "y": y, "desest": desest, "a": tendencia["a"], "b": tendencia["b"],
            "t_fut": tendencia["x_fut"], "tendencia_fut": tendencia["pronostico"],
            "pronostico": tendencia["pronostico"] * indices, **extra}


def _razon_promedio_movil(y, m):
    """Índices por «razón al promedio móvil»: Y / promedio móvil centrado, promediado por período."""
    n = len(y)
    cma = np.full(n, np.nan)
    if m % 2 == 0:
        h = m // 2
        for t in range(h, n - h):
            cma[t] = (0.5 * y[t - h] + y[t - h + 1:t + h].sum() + 0.5 * y[t + h]) / m
    else:
        h = m // 2
        for t in range(h, n - h):
            cma[t] = y[t - h:t + h + 1].mean()
    razon = y / cma
    crudos = np.array([np.nanmean(razon[i::m]) if (~np.isnan(razon[i::m])).any() else np.nan
                       for i in range(m)])
    if np.isnan(crudos).any():
        raise DatosInsuficientes("Con este método se necesitan más años para cubrir todos los períodos.")
    indices = crudos * m / crudos.sum()  # el índice medio debe ser 1.00
    return indices, {"cma": cma, "razon": razon, "crudos": crudos}


# ---------------------------------------------------------------- Suavización
def _errores(y, f):
    """ME, MAD, MSE y MAPE sobre los períodos que tienen pronóstico."""
    ok = ~np.isnan(f)
    e = (y - f)[ok]
    if len(e) == 0:
        return {"ME": np.nan, "MAD": np.nan, "MSE": np.nan, "MAPE": np.nan, "n": 0}
    return {"ME": e.mean(), "MAD": np.abs(e).mean(), "MSE": (e ** 2).mean(),
            "MAPE": (np.abs(e) / y[ok]).mean() * 100, "n": int(ok.sum())}


def promedio_movil(y, k):
    """Ft+1 = (Yt + Yt-1 + ... + Yt-k+1) / k."""
    return promedio_movil_ponderado(y, [1] * int(k))


def promedio_movil_ponderado(y, pesos):
    """Promedio ponderado de los k datos más recientes. `pesos` va del más antiguo al más reciente."""
    y = _serie(y)
    w = np.asarray(pesos, dtype=float)
    k = len(w)
    if k < 1 or w.sum() <= 0 or (w < 0).any():
        raise DatosInsuficientes("Los pesos deben ser no negativos y sumar más que 0.")
    if len(y) <= k:
        raise DatosInsuficientes(f"Se necesitan más de {k} observaciones para el orden {k}.")
    f = np.full(len(y), np.nan)
    for t in range(k, len(y)):
        f[t] = (w * y[t - k:t]).sum() / w.sum()
    siguiente = (w * y[-k:]).sum() / w.sum()
    return {"pronostico": f, "siguiente": siguiente, "errores": _errores(y, f),
            "pesos_normalizados": w / w.sum()}


def suavizacion_exponencial(y, alpha):
    """Ft+1 = α·Yt + (1-α)·Ft  con  F2 = Y1."""
    y = _serie(y)
    if not 0 < alpha <= 1:
        raise DatosInsuficientes("α debe estar entre 0 y 1.")
    if len(y) < 2:
        raise DatosInsuficientes("Se necesitan al menos 2 observaciones.")
    f = np.full(len(y), np.nan)
    f[1] = y[0]
    for t in range(1, len(y) - 1):
        f[t + 1] = alpha * y[t] + (1 - alpha) * f[t]
    siguiente = alpha * y[-1] + (1 - alpha) * f[-1]
    return {"pronostico": f, "siguiente": siguiente, "errores": _errores(y, f)}


def buscar_alpha(y, paso=0.05):
    """MSE y MAD para una malla de α; sirve para elegir el α que minimiza el error."""
    filas = []
    for alpha in np.arange(paso, 1 + 1e-9, paso):
        e = suavizacion_exponencial(y, float(alpha))["errores"]
        filas.append({"α": round(float(alpha), 2), "MSE": e["MSE"], "MAD": e["MAD"]})
    return filas
