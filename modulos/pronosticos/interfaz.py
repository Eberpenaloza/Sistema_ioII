"""Pestaña de Pronósticos: datos históricos, método elegido, pronóstico y medidas de error."""
import json
import re
import sqlite3

import numpy as np
import pandas as pd
import streamlit as st

from base_datos import ejecutar, consultar
from .calculos import (METODOS, VARIANTES_ESTACIONAL, DatosInsuficientes, semipromedios, minimos_cuadrados,
                       estacional, promedio_movil, promedio_movil_ponderado, suavizacion_exponencial,
                       buscar_alpha)

SERIE_NUEVA = [["1", 100], ["2", 110], ["3", 120], ["4", 130]]
TABLA_NUEVA = {"anios": ["Año 1", "Año 2"],
               "filas": [["1", 10, 12], ["2", 14, 16], ["3", 12, 14], ["4", 16, 18]]}


def mostrar_pronosticos():
    caso = _seleccionar_caso()
    k = int(caso.id)
    params = json.loads(caso.params)
    metodo = st.radio("Método de pronóstico", METODOS, index=METODOS.index(caso.metodo), horizontal=True,
                      key=f"metodo_pron_{k}")

    if metodo == "Estacional":
        variante = st.radio("Cálculo del índice estacional", VARIANTES_ESTACIONAL,
                            index=_posicion(VARIANTES_ESTACIONAL, params.get("variante")),
                            horizontal=True, key=f"variante_{k}")
        params["variante"] = variante
        tabla, anios = _editar_tabla(caso)
        serie = None
    else:
        serie = _editar_serie(caso)
        tabla = anios = None

    params = _parametros(metodo, params, k)
    if st.button("💾 Guardar caso", key="guardar_pron", type="primary"):
        _guardar_caso(k, metodo, serie, tabla, anios, params, caso)

    try:
        if metodo == "Estacional":
            _mostrar_estacional(tabla, anios, params["variante"])
        else:
            etiquetas = [str(p) for p in serie.Periodo]
            y = serie.Ventas.astype(float).values
            _MOSTRAR[metodo](etiquetas, y, params)
    except DatosInsuficientes as e:
        st.warning(str(e))


# ---------------------------------------------------------------- Datos del caso
def _posicion(opciones, valor):
    return opciones.index(valor) if valor in opciones else 0


def _seleccionar_caso():
    casos = consultar("SELECT * FROM pronosticos")
    c1, c2 = st.columns([3, 2])
    nombre = c1.selectbox("Caso de pronóstico", casos.nombre)
    nuevo = c2.text_input("Nuevo caso", placeholder="Nombre y presione Enter", key="nuevo_caso_pron")
    if nuevo:
        try:
            ejecutar("INSERT INTO pronosticos(nombre,metodo,serie,tabla,params) VALUES(?,?,?,?,?)",
                     (nuevo, "Mínimos cuadrados", json.dumps(SERIE_NUEVA), json.dumps(TABLA_NUEVA),
                      json.dumps({"horizonte": 3, "pesos": "1,2,3", "alpha": 0.2})))
            st.rerun()
        except sqlite3.IntegrityError:
            c2.warning("Ya existe ese caso.")
    return casos[casos.nombre == nombre].iloc[0]


def _editar_serie(caso):
    df = pd.DataFrame(json.loads(caso.serie), columns=["Periodo", "Ventas"])
    st.caption("Ingrese el histórico en orden cronológico. Los datos iniciales son ejemplos de las diapositivas "
               "de clase; reemplácelos con las ventas del caso.")
    serie = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"serie_{caso.id}")
    serie = serie.dropna(subset=["Ventas"]).assign(Periodo=lambda t: t.Periodo.fillna("").astype(str))
    return serie.reset_index(drop=True)


def _editar_tabla(caso):
    datos = json.loads(caso.tabla)
    anios = [a.strip() for a in st.text_input("Años (columnas, separados por coma)",
                                              ",".join(datos["anios"]), key=f"anios_{caso.id}").split(",")
             if a.strip()]
    n = len(anios)
    filas = [[f[0]] + (list(f[1:]) + [None] * n)[:n] for f in datos["filas"]]
    st.caption("Una fila por período del ciclo (trimestre, mes...) y una columna por año.")
    df = st.data_editor(pd.DataFrame(filas, columns=["Período"] + anios), num_rows="dynamic", width="stretch",
                        key=f"tabla_{caso.id}_{n}")
    return df.dropna(subset=["Período"]).reset_index(drop=True), anios


def _parametros(metodo, params, k):
    if metodo in ("Semipromedios", "Mínimos cuadrados"):
        params["horizonte"] = int(st.number_input("Períodos a pronosticar", min_value=1, max_value=24, step=1,
                                                  value=int(params.get("horizonte", 3)), key=f"hor_{k}"))
    elif metodo == "Promedio móvil":
        params["orden"] = int(st.number_input("Orden k del promedio móvil", min_value=1, max_value=24, step=1,
                                              value=int(params.get("orden", 3)), key=f"orden_{k}"))
    elif metodo == "Promedio móvil ponderado":
        params["pesos"] = st.text_input("Pesos, del dato más antiguo al más reciente (ej. 1,2,3)",
                                        params.get("pesos", "1,2,3"), key=f"pesos_{k}")
    elif metodo == "Suavización exponencial":
        params["alpha"] = st.slider("Constante de suavización α", 0.05, 1.0, float(params.get("alpha", 0.2)),
                                    0.05, key=f"alpha_{k}")
    return params


def _guardar_caso(k, metodo, serie, tabla, anios, params, caso):
    serie_json = (json.dumps([[p, float(v)] for p, v in zip(serie.Periodo, serie.Ventas)])
                  if serie is not None else caso.serie)
    if tabla is not None:
        filas = [[str(f[0])] + [None if pd.isna(v) else float(v) for v in f[1:]] for f in tabla.values.tolist()]
        tabla_json = json.dumps({"anios": anios, "filas": filas})
    else:
        tabla_json = caso.tabla
    ejecutar("UPDATE pronosticos SET metodo=?,serie=?,tabla=?,params=? WHERE id=?",
             (metodo, serie_json, tabla_json, json.dumps(params), k))
    st.success("Guardado en SQLite.")


# ---------------------------------------------------------------- Utilidades de presentación
def _etiquetas_futuras(etiquetas, h):
    """Continúa la numeración final de la etiqueta (2020 → 2021, «Año 4» → «Año 5»); si no hay número, «+1»."""
    coincide = re.match(r"^(.*?)(\d+)$", etiquetas[-1].strip()) if etiquetas else None
    if not coincide:
        return [f"+{i}" for i in range(1, h + 1)]
    prefijo, numero = coincide.groups()
    return [f"{prefijo}{int(numero) + i}" for i in range(1, h + 1)]


def _grafico(etiquetas, real, **otras):
    """Línea con el histórico y las series calculadas (NaN donde no aplican)."""
    n = len(etiquetas)
    datos = {"Real": list(real) + [np.nan] * (len(etiquetas) - len(real))}
    for nombre, valores in otras.items():
        datos[nombre] = list(valores) + [np.nan] * (n - len(valores))
    st.line_chart(pd.DataFrame(datos, index=etiquetas))


def _variacion(ultimo_real, primer_pronostico, unidad=""):
    dif = primer_pronostico - ultimo_real
    pct = dif / ultimo_real * 100 if ultimo_real else float("nan")
    return f"Variación del primer pronóstico respecto al último dato real: {dif:+,.2f}{unidad} ({pct:+.1f} %)."


# ---------------------------------------------------------------- Resultados por método
def _mostrar_semipromedios(etiquetas, y, params):
    h = params["horizonte"]
    r = semipromedios(y, h)
    st.subheader("Método de semipromedios")
    c = st.columns(4)
    c[0].metric("1.er semipromedio", f"{r['a1']:,.2f}")
    c[1].metric("a = 2.º semipromedio", f"{r['a']:,.2f}")
    c[2].metric("b", f"{r['b']:,.2f}")
    c[3].metric("Ecuación", f"Yc = {r['a']:,.0f} + {r['b']:,.0f}·x")
    st.caption("x se cuenta desde el origen x = 0 de la diapositiva (ver tabla); "
               "con una cantidad impar de datos, el dato central se reparte mitad en cada grupo.")
    futuras = _etiquetas_futuras(etiquetas, h)
    tabla = pd.DataFrame({"Período": etiquetas + futuras, "x": list(r["x_hist"]) + list(r["x_fut"]),
                          "Ventas": list(y) + [np.nan] * h,
                          "Pronóstico": [np.nan] * len(y) + list(r["pronostico"])})
    st.dataframe(tabla.round(2), hide_index=True, width="stretch")
    st.success(f"Pronóstico para {futuras[0]}: {r['pronostico'][0]:,.2f}")
    st.caption(_variacion(y[-1], r["pronostico"][0]))
    _grafico(etiquetas + futuras, y, Pronóstico=[np.nan] * (len(y) - 1) + [y[-1]] + list(r["pronostico"]))


def _mostrar_minimos_cuadrados(etiquetas, y, params):
    h = params["horizonte"]
    r = minimos_cuadrados(y, h)
    st.subheader("Método de mínimos cuadrados")
    c = st.columns(4)
    c[0].metric("a (intercepto)", f"{r['a']:,.4f}")
    c[1].metric("b (pendiente)", f"{r['b']:,.4f}")
    c[2].metric("R²", f"{r['r2']:.4f}")
    c[3].metric("Ecuación", f"y = {r['a']:,.2f} + {r['b']:,.2f}x")
    with st.expander("Tabla de factores (x, y, x², xy, y²)"):
        t = pd.DataFrame(r["tabla"])
        t.insert(0, "Período", etiquetas)
        total = {"Período": "TOTAL", **{k: v for k, v in r["sumas"].items()}}
        st.dataframe(pd.concat([t, pd.DataFrame([total])]).round(2), hide_index=True, width="stretch")
    futuras = _etiquetas_futuras(etiquetas, h)
    st.dataframe(pd.DataFrame({"Período": futuras, "x": r["x_fut"], "Pronóstico": r["pronostico"]}).round(2),
                 hide_index=True, width="stretch")
    st.success(f"Pronóstico para {futuras[0]}: {r['pronostico'][0]:,.2f}")
    st.caption(_variacion(y[-1], r["pronostico"][0]))
    _grafico(etiquetas + futuras, y, **{"Recta ajustada": list(r["ajuste"]) + list(r["pronostico"])})


def _mostrar_estacional(tabla, anios, variante):
    m = len(tabla)
    r = estacional(tabla[anios].astype(float).values, variante)
    periodos = [str(p) for p in tabla["Período"]]
    st.subheader("Método estacional (campañas comerciales)")
    if "Xg" in r:
        st.caption(f"I = Xi / Xg, con Xg = promedio general = {r['Xg']:,.2f}")
        indices = pd.DataFrame({"Período": periodos, "Xi (promedio)": r["Xi"], "Índice I": r["indices"]})
    else:
        indices = pd.DataFrame({"Período": periodos, "Razón media": r["crudos"], "Índice I": r["indices"]})
        st.caption("Índice = promedio de (Y / promedio móvil centrado) por período, ajustado para que el índice "
                   "medio sea 1.00.")
    st.dataframe(indices.round(4), hide_index=True, width="stretch")
    st.caption(f"Suma de índices = {r['indices'].sum():.3f} (debe ser {m}); índice medio = {r['indices'].mean():.3f}.")

    c = st.columns(2)
    c[0].metric("Tendencia desestacionalizada", f"T = {r['a']:,.3f} + {r['b']:,.3f}·t")
    siguiente = _etiquetas_futuras([str(a) for a in anios], 1)[0]
    futuros = [f"{siguiente} - {p}" for p in periodos]
    pron = pd.DataFrame({"Período": futuros, "t": r["t_fut"], "Tendencia T": r["tendencia_fut"],
                         "Índice I": r["indices"], "Pronóstico = T × I": r["pronostico"]})
    st.dataframe(pron.round(3), hide_index=True, width="stretch")
    st.success(f"Pronóstico total para {siguiente}: {r['pronostico'].sum():,.2f}")

    with st.expander("Serie original y desestacionalizada"):
        etiquetas = [f"{a} - {p}" for a in anios for p in periodos]
        st.dataframe(pd.DataFrame({"Período": etiquetas, "Ventas": r["y"], "Desestacionalizada": r["desest"]})
                     .round(3), hide_index=True, width="stretch")
    etiquetas_total = [f"{a} - {p}" for a in anios for p in periodos] + futuros
    _grafico(etiquetas_total, r["y"], Pronóstico=[np.nan] * (len(r["y"]) - 1) + [r["y"][-1]] + list(r["pronostico"]))


def _mostrar_suavizado(etiquetas, y, resultado, titulo, formula):
    st.subheader(titulo)
    st.caption(formula)
    st.success(f"Pronóstico para el siguiente período ({_etiquetas_futuras(etiquetas, 1)[0]}): "
               f"{resultado['siguiente']:,.3f}")
    f, e = resultado["pronostico"], resultado["errores"]
    c = st.columns(4)
    c[0].metric("ME (sesgo)", f"{e['ME']:,.3f}")
    c[1].metric("MAD", f"{e['MAD']:,.3f}")
    c[2].metric("MSE", f"{e['MSE']:,.3f}")
    c[3].metric("MAPE", f"{e['MAPE']:.2f} %")
    st.caption(f"Errores calculados sobre {e['n']} períodos con pronóstico.")
    err = y - f
    tabla = pd.DataFrame({"Período": etiquetas, "Yt": y, "Ft": f, "Error": err, "|Error|": np.abs(err),
                          "Error²": err ** 2, "|Error|/Yt %": np.abs(err) / y * 100})
    st.dataframe(tabla.round(3), hide_index=True, width="stretch")
    futura = _etiquetas_futuras(etiquetas, 1)[0]
    _grafico(etiquetas + [futura], y, Pronóstico=list(f) + [resultado["siguiente"]])


def _mostrar_promedio_movil(etiquetas, y, params):
    k = params["orden"]
    r = promedio_movil(y, k)
    _mostrar_suavizado(etiquetas, y, r, f"Promedio móvil simple de orden {k}",
                       "Ft+1 = (Yt + Yt-1 + … + Yt-k+1) / k. Un orden grande suaviza más; uno pequeño sigue "
                       "mejor los cambios de corto plazo.")


def _mostrar_promedio_ponderado(etiquetas, y, params):
    try:
        pesos = [float(p) for p in params["pesos"].split(",") if p.strip()]
    except ValueError:
        raise DatosInsuficientes("Escriba los pesos como números separados por coma, por ejemplo 1,2,3.")
    r = promedio_movil_ponderado(y, pesos)
    texto = ", ".join(f"{p:.3f}" for p in r["pesos_normalizados"])
    _mostrar_suavizado(etiquetas, y, r, f"Promedio móvil ponderado de orden {len(pesos)}",
                       f"Pesos normalizados (del más antiguo al más reciente): {texto}")


def _mostrar_exponencial(etiquetas, y, params):
    alpha = params["alpha"]
    r = suavizacion_exponencial(y, alpha)
    _mostrar_suavizado(etiquetas, y, r, f"Suavización exponencial (α = {alpha:g})",
                       "Ft+1 = α·Yt + (1 − α)·Ft, con F2 = Y1. Un α pequeño reacciona poco a la variabilidad "
                       "aleatoria; uno grande se ajusta rápido a los cambios.")
    with st.expander("Búsqueda del α que minimiza el error"):
        tabla = pd.DataFrame(buscar_alpha(y))
        mejor = tabla.loc[tabla.MSE.idxmin()]
        st.dataframe(tabla.round(3), hide_index=True, width="stretch")
        st.info(f"Menor MSE: α = {mejor['α']:g} (MSE = {mejor.MSE:.3f}).")


_MOSTRAR = {"Semipromedios": _mostrar_semipromedios, "Mínimos cuadrados": _mostrar_minimos_cuadrados,
            "Promedio móvil": _mostrar_promedio_movil, "Promedio móvil ponderado": _mostrar_promedio_ponderado,
            "Suavización exponencial": _mostrar_exponencial}
