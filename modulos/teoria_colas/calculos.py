"""Cálculos de teoría de colas (líneas de espera).

Notación: λ = tasa de llegadas, μ = tasa de servicio (por servidor), s = servidores,
σ = desviación estándar del tiempo de servicio, N = tamaño de la población.
λ y μ deben estar en las mismas unidades de tiempo; los tiempos W y Wq salen en esa unidad.
"""
import math

MODELOS = ["M/M/1", "M/G/1", "M/M/s", "M/M/1/N (población finita)"]


class SistemaInestable(ValueError):
    """Se lanza cuando no se cumple la condición de equilibrio (λ < s·μ)."""


def _verificar_equilibrio(lam, mu, s):
    if lam <= 0 or mu <= 0:
        raise ValueError("λ y μ deben ser mayores que 0.")
    if lam >= s * mu:
        raise SistemaInestable(
            f"Sistema inestable: λ = {lam:g} ≥ s·μ = {s * mu:g}. La cola crecería sin límite.")


def resolver(modelo, lam, mu, s=1, sigma=0.0, poblacion=0):
    """Medidas de desempeño del modelo elegido.

    Devuelve un dict con: rho (utilización), P0, L, Lq, W, Wq y, en M/M/s, P_espera
    (probabilidad de que un cliente tenga que esperar).
    """
    if modelo == "M/M/1":
        return _mm1(lam, mu)
    if modelo == "M/G/1":
        return _mg1(lam, mu, sigma)
    if modelo == "M/M/s":
        return _mms(lam, mu, int(s))
    if modelo.startswith("M/M/1/N"):
        return _poblacion_finita(lam, mu, int(poblacion))
    raise ValueError(f"Modelo desconocido: {modelo}")


def _mm1(lam, mu):
    _verificar_equilibrio(lam, mu, 1)
    rho = lam / mu
    lq = lam ** 2 / (mu * (mu - lam))
    return {"rho": rho, "P0": 1 - rho, "L": lam / (mu - lam), "Lq": lq,
            "W": 1 / (mu - lam), "Wq": lam / (mu * (mu - lam))}


def _mg1(lam, mu, sigma):
    """Fórmula de Pollaczek-Khinchine (diapositiva «Modelo generalizado»)."""
    _verificar_equilibrio(lam, mu, 1)
    if sigma < 0:
        raise ValueError("σ no puede ser negativa.")
    rho = lam / mu
    lq = (lam ** 2 * sigma ** 2 + rho ** 2) / (2 * (1 - rho))
    wq = lq / lam
    return {"rho": rho, "P0": 1 - rho, "L": lq + rho, "Lq": lq, "W": wq + 1 / mu, "Wq": wq}


def _mms(lam, mu, s):
    if s < 1:
        raise ValueError("Debe haber al menos 1 servidor.")
    _verificar_equilibrio(lam, mu, s)
    a = lam / mu
    rho = a / s
    suma = sum(a ** n / math.factorial(n) for n in range(s))
    ultimo = a ** s / math.factorial(s) / (1 - rho)
    p0 = 1 / (suma + ultimo)
    lq = p0 * a ** (s + 1) / (math.factorial(s - 1) * (s - a) ** 2)
    wq = lq / lam
    w = wq + 1 / mu
    return {"rho": rho, "P0": p0, "L": lam * w, "Lq": lq, "W": w, "Wq": wq,
            "P_espera": ultimo * p0}


def _poblacion_finita(lam, mu, n_pob):
    """Un servidor y población finita N; aquí λ es la tasa de llegada POR CLIENTE de la población."""
    if lam <= 0 or mu <= 0:
        raise ValueError("λ y μ deben ser mayores que 0.")
    if n_pob < 1:
        raise ValueError("El tamaño de la población N debe ser al menos 1.")
    r = lam / mu
    terminos = [math.factorial(n_pob) / math.factorial(n_pob - n) * r ** n for n in range(n_pob + 1)]
    p0 = 1 / sum(terminos)
    lq = n_pob - (lam + mu) / lam * (1 - p0)
    l = lq + 1 - p0
    w = l / (lam * (n_pob - l))
    return {"rho": 1 - p0, "P0": p0, "L": l, "Lq": lq, "W": w, "Wq": w - 1 / mu}


def probabilidades_n(modelo, lam, mu, s=1, poblacion=0, n_max=10):
    """Lista [(n, Pn)] con la probabilidad de haber n clientes en el sistema.

    M/G/1 no se incluye: la fórmula Pn = P0·ρⁿ solo es exacta con servicio exponencial.
    """
    if modelo == "M/G/1":
        return []
    r = resolver(modelo, lam, mu, s, 0, poblacion)
    p0, a = r["P0"], lam / mu
    if modelo.startswith("M/M/1/N"):
        n_pob = int(poblacion)
        return [(n, p0 * math.factorial(n_pob) / math.factorial(n_pob - n) * a ** n)
                for n in range(min(n_max, n_pob) + 1)]
    s = 1 if modelo == "M/M/1" else int(s)
    return [(n, p0 * a ** n / math.factorial(n) if n <= s
             else p0 * a ** n / (math.factorial(s) * s ** (n - s)))
            for n in range(n_max + 1)]


def costos(L, s, cs, cw, horas, formula_diapositiva=False):
    """Costo del sistema: C_servidor = Cs·S·h  y  C_espera = Cw·h·L.

    La diapositiva escribe C_espera = Cw·S·h·L; con `formula_diapositiva=True` se
    reproduce tal cual (multiplica además por S).
    """
    c_servidor = cs * s * horas
    c_espera = cw * horas * L * (s if formula_diapositiva else 1)
    return {"C_servidor": c_servidor, "C_espera": c_espera, "C_total": c_servidor + c_espera}


def costos_por_servidores(lam, mu, cs, cw, horas, s_min, s_max, formula_diapositiva=False):
    """Costo total para cada número de servidores en M/M/s (solo valores estables)."""
    filas = []
    for s in range(max(1, s_min), s_max + 1):
        if lam >= s * mu:
            continue
        r = _mms(lam, mu, s)
        filas.append({"Servidores": s, "Utilización": r["rho"], "L": r["L"],
                      **costos(r["L"], s, cs, cw, horas, formula_diapositiva)})
    return filas
