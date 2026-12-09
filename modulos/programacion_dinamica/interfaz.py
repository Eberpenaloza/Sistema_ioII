"""Pestaña de Programación dinámica: datos del caso, tablas por etapa (análisis) y política óptima (decisión)."""
import json
import math
import sqlite3
from collections import defaultdict

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from base_datos import ejecutar, consultar
from base_datos.ejemplos_pd import (TIPOS, TODOS_LOS_MODELOS, datos_por_defecto, M_RUTA, M_MOCHILA,
                                    M_ASIGNACION, M_FUERZA, M_REPOSICION, M_FRACASO, M_LECHE, M_URNA,
                                    M_APUESTA, M_MARKOV)
from utilidades.numeros import a_numero
from .calculos import (DatosInvalidos, ruta_mas_corta, mochila, asignacion_tareas, fuerza_laboral,
                       reposicion_equipo, asignacion_fracaso, reparto_demanda, sorteo_urna, apuesta_meta,
                       decision_markov)


def mostrar_programacion_dinamica():
    caso = _seleccionar_caso()
    k = int(caso.id)
    tipo_guardado = next((t for t, ms in TIPOS.items() if caso.modelo in ms), "Determinística")
    tipos = list(TIPOS)
    tipo = st.radio("Tipo de programación dinámica", tipos, index=tipos.index(tipo_guardado), horizontal=True,
                    key=f"tipo_pd_{k}")
    modelos = TIPOS[tipo]
    modelo = st.radio("Modelo", modelos, index=modelos.index(caso.modelo) if caso.modelo in modelos else 0,
                      horizontal=True, key=f"modelo_pd_{k}_{tipo}")
    if modelo == caso.modelo:
        datos = json.loads(caso.datos)
    else:
        datos = datos_por_defecto(modelo)
        st.info("Se cargaron datos de ejemplo de este modelo; reemplácelos con los de su problema y guarde el caso.")
    kk = f"{k}_{TODOS_LOS_MODELOS.index(modelo)}"

    editor, resolver = _MODELOS[modelo]
    try:
        datos = editor(datos, kk)
    except DatosInvalidos as e:
        st.warning(str(e))
        return
    if st.button("💾 Guardar caso", key="guardar_pd"):
        ejecutar("UPDATE prog_dinamica SET modelo=?, datos=? WHERE id=?", (modelo, json.dumps(datos), k))
        st.success("Guardado en SQLite.")
    try:
        resolver(datos)
    except (DatosInvalidos, KeyError, IndexError, ValueError) as e:
        st.warning(f"No se pudo resolver con los datos actuales: {e}")


# ---------------------------------------------------------------- Selección y creación de casos
def _crear_caso():
    nombre = st.session_state.get("nuevo_caso_pd", "").strip()
    st.session_state["nuevo_caso_pd"] = ""
    if not nombre:
        return
    try:
        ejecutar("INSERT INTO prog_dinamica(nombre,modelo,datos) VALUES(?,?,?)",
                 (nombre, M_MOCHILA, json.dumps(datos_por_defecto(M_MOCHILA))))
        st.session_state["caso_pd"] = nombre
        st.session_state["aviso_pd"] = ""
    except sqlite3.IntegrityError:
        st.session_state["aviso_pd"] = "Ya existe ese caso."


def _seleccionar_caso():
    casos = consultar("SELECT * FROM prog_dinamica")
    c1, c2 = st.columns([3, 2])
    nombre = c1.selectbox("Caso de programación dinámica", casos.nombre, key="caso_pd")
    c2.text_input("Nuevo caso", placeholder="Nombre y presione Enter", key="nuevo_caso_pd",
                  on_change=_crear_caso)
    if st.session_state.get("aviso_pd"):
        c2.warning(st.session_state["aviso_pd"])
    return casos[casos.nombre == nombre].iloc[0]


# ---------------------------------------------------------------- Utilidades de presentación
def _num(v, dec=4):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "-"
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}"
    return f"{v:,.{dec}f}".rstrip("0").rstrip(".")


def _unidades(xs):
    return ", ".join(str(x) for x in xs)


def _tabla_etapa(filas, columnas, estado, col_estado, col_dec="x*", col_x=lambda x: f"x={x}", nombre_dec=str):
    """DataFrame de una etapa: estado, valor de cada decisión, valor óptimo f* y decisión óptima."""
    datos = []
    for f in filas:
        fila = {col_estado: estado(f)}
        for x in columnas:
            fila[col_x(x)] = _num(f["valores"].get(x))
        fila["f*"] = _num(f["f"])
        fila[col_dec] = " o ".join(nombre_dec(x) for x in f["x"])
        datos.append(fila)
    return pd.DataFrame(datos)


def _mostrar_alternativas(alternativas, formato):
    if len(alternativas) > 1:
        st.caption("Hay soluciones óptimas alternativas (empates): "
                   + "  |  ".join(formato(a) for a in alternativas))


def _num_entero(v, por_defecto=0):
    return int(round(a_numero(v, por_defecto)))


# ================================================================= DETERMINÍSTICA: ruta más corta
def _editar_ruta(d, kk):
    st.caption("Una fila por arco dirigido (Desde → Hasta) con su distancia. La red no debe tener ciclos. "
               "Las etapas se forman según la cantidad de arcos desde el origen.")
    df = pd.DataFrame(d["arcos"], columns=["Desde", "Hasta", "Distancia"]).astype({"Desde": str, "Hasta": str})
    ed = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"arcos_{kk}")
    ed = ed.dropna(subset=["Desde", "Hasta", "Distancia"])
    arcos = [[str(a).strip(), str(b).strip(), float(c)] for a, b, c in ed.itertuples(index=False)
             if str(a).strip() and str(b).strip()]
    nodos = list(dict.fromkeys([a for a, _, _ in arcos] + [b for _, b, _ in arcos]))
    res = {"arcos": arcos, "origen": d["origen"], "destino": d["destino"], "objetivo": d.get("objetivo", "min")}
    if len(nodos) < 2:
        return res
    c1, c2, c3 = st.columns(3)
    res["origen"] = c1.selectbox("Nodo de origen", nodos, index=nodos.index(d["origen"]) if d["origen"] in nodos
                                 else 0, key=f"origen_{kk}")
    res["destino"] = c2.selectbox("Nodo de destino", nodos, index=nodos.index(d["destino"]) if d["destino"] in nodos
                                  else len(nodos) - 1, key=f"destino_{kk}")
    opciones = ["Minimizar (ruta más corta)", "Maximizar (ruta más larga)"]
    eleccion = c3.radio("Objetivo", opciones, index=0 if res["objetivo"] == "min" else 1, key=f"obj_ruta_{kk}")
    res["objetivo"] = "min" if eleccion == opciones[0] else "max"
    return res


def _resolver_ruta(d):
    r = ruta_mas_corta(d["arcos"], d["origen"], d["destino"], d["objetivo"])
    palabra = "más corta" if d["objetivo"] == "min" else "más larga"
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("f(i) = " + ("mín" if d["objetivo"] == "min" else "máx")
               + " { d(i, j) + f(j) } sobre los arcos que salen del nodo i; f(destino) = 0. "
                 "Cada celda muestra d(i, j) + f(j) = total.")
    for t in r["tablas"]:
        st.markdown(f"**Etapa {t['etapa']}**")
        filas = []
        for f in t["filas"]:
            fila = {"Nodo i": f["nodo"]}
            for j in t["columnas"]:
                if j in f["valores"]:
                    dist = f["distancias"][j]
                    fila[f"→ {j}"] = f"{_num(dist)} + {_num(f['valores'][j] - dist)} = {_num(f['valores'][j])}"
                else:
                    fila[f"→ {j}"] = "-"
            fila["f(i)"] = _num(f["f"])
            fila["Mejor siguiente nodo"] = " o ".join(f["x"])
            filas.append(fila)
        st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")

    st.subheader("Fase de decisión")
    c = st.columns(2)
    c[0].metric(f"Distancia {palabra}", _num(r["valor"]))
    c[1].metric("Ruta óptima", " → ".join(r["ruta"]))
    _mostrar_alternativas(r["alternativas"], lambda a: " → ".join(a))
    _grafico_red(r, d["arcos"])


def _grafico_red(r, arcos):
    capas, orden = r["capas"], r["orden"]
    por_capa = defaultdict(list)
    for u in orden:
        por_capa[capas[u]].append(u)
    pos = {u: (c, (len(us) - 1) / 2 - i) for c, us in por_capa.items() for i, u in enumerate(us)}
    optimos = {(a, b) for ruta in r["alternativas"] for a, b in zip(ruta, ruta[1:])}
    fig, ax = plt.subplots(figsize=(max(6.0, 2.0 * len(por_capa)), max(3.0, 1.1 * max(map(len, por_capa.values())))))
    for i, j, dist in arcos:
        if i not in pos or j not in pos:
            continue
        (x1, y1), (x2, y2) = pos[i], pos[j]
        elegido = (i, j) in optimos
        color = "#d62728" if elegido else "#9aa0a6"
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=1,
                    arrowprops=dict(arrowstyle="->", color=color, lw=2.4 if elegido else 1.0,
                                    shrinkA=22, shrinkB=22))
        ax.text(x1 + (x2 - x1) * 0.35, y1 + (y2 - y1) * 0.35 + 0.07, _num(dist), fontsize=8, color=color,
                ha="center", zorder=3)
    for u, (x, y) in pos.items():
        ax.text(x, y, u, ha="center", va="center", fontsize=9, zorder=4,
                bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#1f77b4"))
    ax.set_xlim(-0.5, max(c for c in por_capa) + 0.5)
    ax.axis("off")
    st.pyplot(fig)
    plt.close(fig)


# ================================================================= DETERMINÍSTICA: mochila
def _editar_mochila(d, kk):
    capacidad = st.number_input("Capacidad total W (peso del barco o de la mochila)", min_value=1, step=1,
                                value=int(d["capacidad"]), key=f"cap_{kk}")
    st.caption("Una fila por artículo (etapa). Peso entero; «Máx. unidades» 0 significa sin límite "
               "(mᵢ ≤ W/wᵢ); use 1 para el modelo 0/1.")
    df = pd.DataFrame(d["articulos"], columns=["Artículo", "Peso wᵢ", "Ingreso unitario rᵢ", "Máx. unidades"])
    ed = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"art_{kk}")
    ed = ed.dropna(subset=["Peso wᵢ", "Ingreso unitario rᵢ"])
    arts = [[str(n) if n is not None and not pd.isna(n) else f"Artículo {i + 1}", a_numero(p), a_numero(v),
             _num_entero(m)] for i, (n, p, v, m) in enumerate(ed.itertuples(index=False))]
    return {"capacidad": int(capacidad), "articulos": arts}


def _resolver_mochila(d):
    r = mochila(d["articulos"], d["capacidad"])
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado xᵢ = capacidad aún disponible.  fᵢ(xᵢ) = máx { rᵢ·mᵢ + fᵢ₊₁(xᵢ − wᵢ·mᵢ) }")
    _mostrar_tablas_recursos(r, "Capacidad disponible xᵢ", lambda x: f"m={x}", "m*")
    st.subheader("Fase de decisión")
    filas = [{"Artículo": a[0], "Unidades m*": x, "Peso total": a[1] * x, "Ingreso": a[2] * x}
             for a, x in zip(d["articulos"], r["plan"])]
    c = st.columns(3)
    c[0].metric("Ingreso total máximo", _num(r["valor"]))
    c[1].metric("Peso utilizado", f"{_num(r['usado'])} de {d['capacidad']}")
    c[2].metric("Capacidad sobrante", _num(r["sobrante"]))
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    _mostrar_alternativas(r["alternativas"], lambda a: "(" + ", ".join(map(str, a)) + ")")


def _mostrar_tablas_recursos(r, col_estado, col_x, col_dec, fmt=None):
    for t in r["tablas"]:
        st.markdown(f"**Etapa {t['etapa']} - {t['nombre']}**")
        tabla = _tabla_etapa(t["filas"], t["columnas"], lambda f: f["estado"], col_estado, col_dec, col_x)
        st.dataframe(tabla, hide_index=True, width="stretch")


# ================================================================= DETERMINÍSTICA / PROBABILÍSTICA: asignación
def _editar_matriz_etapas(d, kk, etiqueta_fila, etiqueta_total, unidad_columna, probabilidades):
    c1, c2 = st.columns(2)
    total = c1.number_input(etiqueta_total, min_value=0, step=1, value=int(d["total"]), key=f"total_{kk}")
    maximo = c2.number_input(f"Máximo de {unidad_columna} por {etiqueta_fila.lower()} (columnas de la tabla)",
                             min_value=1, max_value=10, step=1, value=int(d["max_unidades"]), key=f"maxu_{kk}")
    n = int(maximo)
    cols = [etiqueta_fila] + [f"x={x}" for x in range(n + 1)]
    filas = [[f[0]] + (list(f[1:]) + [None] * (n + 1))[:n + 1] for f in d["tareas"]]
    st.caption(("Probabilidad de fracaso de cada equipo según los científicos asignados."
                if probabilidades else f"Rendimiento de cada {etiqueta_fila.lower()} según los {unidad_columna} asignados.")
               + " Una fila por etapa; el orden de las filas es el orden de las etapas.")
    ed = st.data_editor(pd.DataFrame(filas, columns=cols), num_rows="dynamic", width="stretch",
                        key=f"matriz_{kk}_{n}")
    ed = ed.dropna(subset=[etiqueta_fila])
    tareas = [[str(f[0])] + [a_numero(v) for v in f[1:]] for f in ed.values.tolist()]
    return {"total": int(total), "max_unidades": n, "tareas": tareas}


def _editar_asignacion(d, kk):
    res = _editar_matriz_etapas(d, kk, "Tarea", "Recurso total disponible (personas)", "personas", False)
    c1, c2 = st.columns(2)
    objetivos = ["Maximizar utilidad", "Minimizar costo"]
    eleccion = c1.radio("Objetivo", objetivos, index=0 if d.get("objetivo", "max") == "max" else 1,
                        horizontal=True, key=f"obj_asig_{kk}")
    res["objetivo"] = "max" if eleccion == objetivos[0] else "min"
    res["usar_todo"] = c2.checkbox("Obligar a asignar todo el recurso", value=bool(d.get("usar_todo", False)),
                                   key=f"todo_asig_{kk}")
    return res


def _resolver_asignacion(d):
    tareas = [(t[0], t[1:]) for t in d["tareas"]]
    r = asignacion_tareas(tareas, d["total"], d["objetivo"], d["usar_todo"])
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado eₙ = recurso disponible.  fₙ(eₙ, xₙ) = Rendimiento(xₙ) + f*ₙ₊₁(eₙ − xₙ)")
    _mostrar_tablas_recursos(r, "Estado eₙ (disponibles)", lambda x: f"x={x}", "x*")
    st.subheader("Fase de decisión")
    filas = [{"Etapa": t[0], "Asignar x*": x, "Rendimiento": _num(t[1 + x])} for t, x in zip(d["tareas"], r["plan"])]
    c = st.columns(2)
    c[0].metric("Rendimiento óptimo acumulado", _num(r["valor"]))
    c[1].metric("Recurso asignado", f"{r['usado']} de {d['total']}")
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    _mostrar_alternativas(r["alternativas"], lambda a: "(" + ", ".join(map(str, a)) + ")")


# ================================================================= DETERMINÍSTICA: fuerza laboral
def _editar_fuerza(d, kk):
    c = st.columns(4)
    c_exceso = c[0].number_input("Costo de exceso por trabajador y semana", min_value=0.0, value=float(d["c_exceso"]),
                                 key=f"cexc_{kk}")
    c_fijo = c[1].number_input("Costo fijo de contratación", min_value=0.0, value=float(d["c_fijo"]),
                               key=f"cfijo_{kk}")
    c_var = c[2].number_input("Costo por trabajador contratado", min_value=0.0, value=float(d["c_var"]),
                              key=f"cvar_{kk}")
    inicial = c[3].number_input("Trabajadores al inicio", min_value=0, step=1, value=int(d["inicial"]),
                                key=f"ini_{kk}")
    st.caption("Costo de la semana = exceso·(x − r) + [costo fijo + costo por trabajador·(x − s) si se contrata], "
               "con x = plantilla de la semana, r = requerida y s = plantilla de la semana anterior.")
    df = pd.DataFrame({"Semana": list(range(1, len(d["req"]) + 1)), "Requeridos": d["req"]})
    ed = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"req_{kk}_{len(d['req'])}")
    req = [_num_entero(v) for v in ed["Requeridos"].dropna()]
    return {"req": req, "c_exceso": c_exceso, "c_fijo": c_fijo, "c_var": c_var, "inicial": int(inicial)}


def _resolver_fuerza(d):
    r = fuerza_laboral(d["req"], d["c_exceso"], d["c_fijo"], d["c_var"], d["inicial"])
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado sₙ = plantilla de la semana anterior.  fₙ(sₙ, xₙ) = costo de la semana + f*ₙ₊₁(xₙ), "
               "con rₙ ≤ xₙ ≤ máx(rₙ, ..., r₅) (más personal que el mayor requerimiento futuro nunca conviene).")
    for t in r["tablas"]:
        st.markdown(f"**Semana {t['etapa']}** (requeridos: {t['requerido']})")
        st.dataframe(_tabla_etapa(t["filas"], t["columnas"], lambda f: f["estado"], "Estado sₙ", "x*"),
                     hide_index=True, width="stretch")
    st.subheader("Fase de decisión")
    c = st.columns(2)
    c[0].metric("Costo total mínimo", f"{_num(r['valor'])}")
    c[1].metric("Plan de plantilla", " - ".join(map(str, r["plan"])))
    desglose = pd.DataFrame(r["desglose"])
    st.dataframe(desglose.map(_num) if hasattr(desglose, "map") else desglose, hide_index=True, width="stretch")
    st.bar_chart(pd.DataFrame({"Requeridos": d["req"], "Plantilla del plan": r["plan"]},
                              index=[f"S{i + 1}" for i in range(len(d["req"]))]))
    _mostrar_alternativas(r["alternativas"], lambda a: "(" + ", ".join(map(str, a)) + ")")


# ================================================================= DETERMINÍSTICA: reposición de equipo
def _editar_reposicion(d, kk):
    c = st.columns(4)
    horizonte = c[0].number_input("Horizonte (años)", min_value=1, max_value=15, step=1, value=int(d["horizonte"]),
                                  key=f"hor_{kk}")
    edad = c[1].number_input("Edad actual de la máquina", min_value=1, step=1, value=int(d["edad"]), key=f"edad_{kk}")
    costo = c[2].number_input("Costo de una máquina nueva", min_value=0.0, value=float(d["costo_nueva"]),
                              key=f"cnueva_{kk}")
    edad_max = c[3].number_input("Edad máxima (debe reemplazarse)", min_value=1, step=1, value=int(d["edad_max"]),
                                 key=f"emax_{kk}")
    st.caption("Tabla por edad t: ingreso I(t), costo de operación C(t) y valor de recuperación R(t) "
               "(R(0) no se usa). Al terminar el horizonte la máquina se vende.")
    df = pd.DataFrame(d["tabla"], columns=["Edad t", "Ingreso I(t)", "Costo de operación C(t)",
                                           "Valor de recuperación R(t)"])
    ed = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"repo_{kk}")
    ed = ed.dropna(subset=["Edad t"]).sort_values("Edad t")
    tabla = [[_num_entero(t), a_numero(i), a_numero(c_), None if pd.isna(r) else float(r)]
             for t, i, c_, r in ed.itertuples(index=False)]
    return {"horizonte": int(horizonte), "edad": int(edad), "costo_nueva": float(costo), "edad_max": int(edad_max),
            "tabla": tabla}


def _resolver_reposicion(d):
    tabla = sorted(d["tabla"], key=lambda f: f[0])
    if [f[0] for f in tabla] != list(range(len(tabla))):
        raise DatosInvalidos("La columna «Edad t» debe ser 0, 1, 2, ... sin saltos.")
    r = reposicion_equipo(d["horizonte"], d["edad"], d["costo_nueva"], d["edad_max"], [f[1] for f in tabla],
                          [f[2] for f in tabla], [f[3] for f in tabla])
    nombres = {"C": "Conservar", "R": "Reemplazar"}
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado t = edad de la máquina al inicio del año.  Conservar: I(t) − C(t) + f*ₙ₊₁(t+1).  "
               "Reemplazar: I(0) − C(0) + R(t) − costo + f*ₙ₊₁(1).  En el último año se vende la máquina.")
    for t in r["tablas"]:
        st.markdown(f"**Etapa {t['etapa']} (año {t['etapa']})**")
        st.dataframe(_tabla_etapa(t["filas"], ["C", "R"], lambda f: f["edad"], "Edad t", "Decisión óptima",
                                  lambda x: nombres[x], lambda x: nombres[x]),
                     hide_index=True, width="stretch")
    st.subheader("Fase de decisión")
    c = st.columns(2)
    c[0].metric("Beneficio neto máximo", _num(r["valor"]))
    c[1].metric("Política óptima", " - ".join(r["plan"]))
    st.dataframe(pd.DataFrame({"Año": range(1, len(r["plan"]) + 1), "Decisión": [nombres[x] for x in r["plan"]]}),
                 hide_index=True, width="stretch")
    _mostrar_alternativas(r["alternativas"], lambda a: "-".join(a))
    st.caption("C = conservar, R = reemplazar.")


# ================================================================= PROBABILÍSTICA: probabilidad de fracaso
def _editar_fracaso(d, kk):
    return _editar_matriz_etapas(d, kk, "Equipo", "Científicos adicionales disponibles", "científicos", True)


def _resolver_fracaso(d):
    equipos = [(t[0], t[1:]) for t in d["tareas"]]
    r = asignacion_fracaso(equipos, d["total"])
    actual = math.prod(e[1][0] for e in equipos)
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado sₙ = científicos aún disponibles.  fₙ(sₙ, xₙ) = pₙ(xₙ) · f*ₙ₊₁(sₙ − xₙ)  (se minimiza).")
    _mostrar_tablas_recursos(r, "Estado sₙ (disponibles)", lambda x: f"x={x}", "x*")
    st.subheader("Fase de decisión")
    c = st.columns(3)
    c[0].metric("Prob. de fracaso sin refuerzos", _num(actual))
    c[1].metric("Prob. de fracaso mínima", _num(r["valor"]))
    c[2].metric("Éxito de al menos un equipo", f"{1 - r['valor']:.2%}")
    filas = [{"Equipo": e[0], "Científicos x*": x, "Prob. de fracaso": _num(e[1][x])} for e, x in zip(equipos, r["plan"])]
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    _mostrar_alternativas(r["alternativas"], lambda a: "(" + ", ".join(map(str, a)) + ")")


# ================================================================= PROBABILÍSTICA: reparto con demanda aleatoria
def _editar_leche(d, kk):
    c = st.columns(4)
    galones = c[0].number_input("Unidades a repartir", min_value=1, step=1, value=int(d["galones"]), key=f"gal_{kk}")
    precio = c[1].number_input("Precio de venta por unidad", min_value=0.0, value=float(d["precio"]), key=f"pv_{kk}")
    costo = c[2].number_input("Costo de compra por unidad", min_value=0.0, value=float(d["costo"]), key=f"cc_{kk}")
    recup = c[3].number_input("Valor de recuperación por unidad no vendida", min_value=0.0,
                              value=float(d["recuperacion"]), key=f"rec_{kk}")
    clientes = [x.strip() for x in st.text_input("Clientes (columnas, separados por coma)", ",".join(d["clientes"]),
                                                  key=f"cli_{kk}").split(",") if x.strip()]
    n = len(clientes)
    filas = [[f[0]] + (list(f[1:]) + [0.0] * n)[:n] for f in d["filas"]]
    st.caption("Probabilidad de cada demanda diaria (filas) para cada cliente (columnas). Cada columna debe sumar 1.")
    ed = st.data_editor(pd.DataFrame(filas, columns=["Demanda"] + clientes), num_rows="dynamic", width="stretch",
                        key=f"dem_{kk}_{n}")
    ed = ed.dropna(subset=["Demanda"])
    filas = [[_num_entero(f[0])] + [a_numero(v) for v in f[1:]] for f in ed.values.tolist()]
    return {"galones": int(galones), "precio": precio, "costo": costo, "recuperacion": recup, "clientes": clientes,
            "filas": filas}


def _resolver_leche(d):
    demandas = [f[0] for f in d["filas"]]
    probs = [(c, [f[1 + i] for f in d["filas"]]) for i, c in enumerate(d["clientes"])]
    r = reparto_demanda(demandas, probs, d["galones"], d["precio"], d["recuperacion"])
    st.subheader("Ingreso esperado por cliente iₙ(x)")
    st.caption("iₙ(x) = Σ p(d)·[precio·mín(x, d) + recuperación·máx(x − d, 0)]: las unidades enviadas que el cliente "
               "no compra se recuperan al valor indicado y no pueden enviarse a otro cliente.")
    tope = max(len(i) for _, i in r["ingresos_esperados"])
    tabla = pd.DataFrame({"x": range(tope)})
    for nombre, ing in r["ingresos_esperados"]:
        tabla[nombre] = [_num(ing[x]) if x < len(ing) else "-" for x in range(tope)]
    st.dataframe(tabla, hide_index=True, width="stretch")
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado sₙ = unidades aún por repartir.  fₙ(sₙ, xₙ) = iₙ(xₙ) + f*ₙ₊₁(sₙ − xₙ); "
               "se reparte todo y a cada cliente se le envía como máximo su mayor demanda posible.")
    _mostrar_tablas_recursos(r, "Estado sₙ (disponibles)", lambda x: f"x={x}", "x*")
    st.subheader("Fase de decisión")
    inversion = d["costo"] * d["galones"]
    c = st.columns(3)
    c[0].metric("Ingreso esperado", _num(r["valor"]))
    c[1].metric("Costo de compra", _num(inversion))
    c[2].metric("Utilidad esperada", _num(r["valor"] - inversion))
    filas = [{"Cliente": n, "Enviar x*": x} for (n, _), x in zip(probs, r["plan"])]
    st.dataframe(pd.DataFrame(filas), hide_index=True, width="stretch")
    _mostrar_alternativas(r["alternativas"], lambda a: "(" + ", ".join(map(str, a)) + ")")


# ================================================================= PROBABILÍSTICA: sorteo con urna
def _editar_urna(d, kk):
    c = st.columns(4)
    verdes = c[0].number_input("Bolas verdes (ganan)", min_value=0, step=1, value=int(d["verdes"]), key=f"ver_{kk}")
    rojas = c[1].number_input("Bolas rojas (pierden todo)", min_value=0, step=1, value=int(d["rojas"]),
                              key=f"roj_{kk}")
    premio = c[2].number_input("Dinero inicial", min_value=0.0, value=float(d["premio"]), key=f"pre_{kk}")
    factor = c[3].number_input("Factor al sacar bola verde", min_value=0.0, value=float(d["factor"]),
                               key=f"fac_{kk}")
    st.caption("Las bolas extraídas no se reponen. En cada momento se decide entre desistir y quedarse con el "
               "dinero o continuar: con bola roja se pierde todo y con bola verde el dinero se multiplica por el factor.")
    return {"verdes": int(verdes), "rojas": int(rojas), "premio": premio, "factor": factor}


def _resolver_urna(d):
    r = sorteo_urna(d["verdes"], d["rojas"], d["premio"], d["factor"])
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("V = máx { dinero actual (desistir) ; P(verde) · V(siguiente) (continuar) }. "
               "Cada fila es un momento de decisión (después de k bolas verdes).")
    tabla = pd.DataFrame([{"Verdes ya sacadas": f["k"], "Bolas en la urna": f["bolas"],
                           "Verdes en la urna": f["verdes"], "Dinero actual": _num(f["dinero"]),
                           "P(verde)": _num(f["p_verde"]), "Desistir": _num(f["detener"]),
                           "Continuar (valor esperado)": _num(f["continuar"]), "Valor óptimo": _num(f["f"]),
                           "Decisión": f["decision"]} for f in r["filas"]])
    st.dataframe(tabla, hide_index=True, width="stretch")
    st.subheader("Fase de decisión")
    c = st.columns(2)
    c[0].metric("Valor esperado óptimo", _num(r["valor"]))
    c[1].metric("Decisión inicial", r["filas"][0]["decision"])
    seguir = [f["k"] for f in r["filas"] if f["decision"] == "Continuar"]
    if seguir:
        st.info(f"Política: continuar mientras haya salido a lo sumo {max(seguir)} bola(s) verde(s) y desistir "
                "después. Con \"Indiferente\" ambas decisiones dan el mismo valor esperado.")
    else:
        st.info("Política: desistir de inmediato.")


# ================================================================= PROBABILÍSTICA: apuesta con meta
def _editar_apuesta(d, kk):
    c = st.columns(3)
    unidad = c[0].number_input("Unidad de apuesta", min_value=1.0, value=float(d["unidad"]), key=f"uni_{kk}")
    capital = c[1].number_input("Capital inicial", min_value=0.0, value=float(d["capital"]), key=f"capi_{kk}")
    ganancia = c[2].number_input("Ganancia que se desea obtener", min_value=0.0, value=float(d["ganancia"]),
                                 key=f"gan_{kk}")
    c = st.columns(3)
    jugadas = c[0].number_input("Número de jugadas", min_value=1, max_value=12, step=1, value=int(d["jugadas"]),
                                key=f"jug_{kk}")
    p = c[1].number_input("Probabilidad de ganar cada jugada", min_value=0.01, max_value=0.99,
                          value=float(d["p"]), step=0.01, key=f"pg_{kk}")
    minima = c[2].number_input("Apuesta mínima por jugada (unidades)", min_value=0, step=1,
                               value=int(d.get("apuesta_min", 0)), key=f"amin_{kk}")
    return {"unidad": unidad, "capital": capital, "ganancia": ganancia, "jugadas": int(jugadas), "p": p,
            "apuesta_min": int(minima)}


def _resolver_apuesta(d):
    meta_unidades = math.ceil((d["capital"] + d["ganancia"]) / d["unidad"] - 1e-9)
    capital_unidades = int(round(d["capital"] / d["unidad"]))
    st.caption(f"Meta: terminar con {_num(d['capital'] + d['ganancia'])} (capital inicial + ganancia deseada) = "
               f"{meta_unidades} unidades. Capital inicial: {capital_unidades} unidades de {_num(d['unidad'])}. "
               "Si el enunciado habla de terminar con una cantidad total, escriba la ganancia como esa cantidad "
               "menos el capital inicial.")
    r = apuesta_meta(d["unidad"], meta_unidades, d["jugadas"], d["p"], capital_unidades, d["apuesta_min"])
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption("Estado sₙ = fortuna en unidades al iniciar la jugada n.  fₙ(sₙ) = máx_b { p·fₙ₊₁(sₙ + b) + "
               "(1 − p)·fₙ₊₁(sₙ − b) };  fₙ₊₁(s) = 1 si s ≥ meta y 0 en caso contrario. "
               "Cada celda es la probabilidad de alcanzar la meta apostando b unidades.")
    for t in r["tablas"]:
        st.markdown(f"**Jugada {t['etapa']}**")
        st.dataframe(_tabla_etapa(t["filas"], t["columnas"], lambda f: f["estado"], "Fortuna sₙ (unid.)", "b*",
                                  lambda b: f"b={b}"), hide_index=True, width="stretch")
    st.subheader("Fase de decisión")
    c = st.columns(2)
    c[0].metric("Máxima probabilidad de alcanzar la meta", f"{r['valor']:.2%}")
    c[1].metric("Primera apuesta (unidades)", " o ".join(map(str, r["primera_apuesta"])))
    st.info("Después de cada jugada, vuelva a la tabla de la jugada siguiente y busque su fortuna actual: "
            "la columna b* indica cuánto apostar.")


# ================================================================= PROBABILÍSTICA: decisión markoviana
def _lista_texto(etiqueta, valores, clave):
    return [x.strip() for x in st.text_input(etiqueta, ",".join(valores), key=clave).split(",") if x.strip()]


def _editar_markov(d, kk):
    c = st.columns(2)
    estados = _lista_texto("Estados (separados por coma)", d["estados"], f"est_{kk}")
    acciones = _lista_texto("Decisiones (separadas por coma)", d["acciones"], f"acc_{kk}")
    m, k = len(estados), len(acciones)
    if m < 2 or k < 1:
        raise DatosInvalidos("Ingrese al menos 2 estados y 1 decisión.")
    c = st.columns(4)
    anios = c[0].number_input("Años (etapas)", min_value=1, max_value=20, step=1, value=int(d["anios"]),
                              key=f"anios_md_{kk}")
    tasa = c[1].number_input("Tasa de interés anual (0.15 = 15 %)", min_value=0.0, value=float(d["tasa"]),
                             format="%.4f", key=f"tasa_md_{kk}")
    inicial = c[2].selectbox("Estado inicial", estados, index=estados.index(d["inicial"]) if d["inicial"] in estados
                             else 0, key=f"ini_md_{kk}_{m}")
    st.caption("Beneficio anual por estado, valor al terminar el horizonte (venta) y costo de cada decisión.")
    base = pd.DataFrame({"Estado": estados,
                         "Beneficio anual": (list(d["beneficio"]) + [0.0] * m)[:m],
                         "Valor final (venta)": (list(d["venta"]) + [0.0] * m)[:m]})
    ed = st.data_editor(base, width="stretch", hide_index=True, disabled=["Estado"], key=f"ben_{kk}_{m}")
    costos_df = pd.DataFrame({"Decisión": acciones, "Costo": (list(d["costos_accion"]) + [0.0] * k)[:k]})
    ed_c = st.data_editor(costos_df, width="stretch", hide_index=True, disabled=["Decisión"], key=f"cacc_{kk}_{k}")
    matrices = {}
    st.markdown("**Probabilidades de transición** (cada fila debe sumar 1)")
    for a in acciones:
        previa = d["matrices"].get(a)
        if previa is None or len(previa) != m or any(len(f) != m for f in previa):
            previa = [[1.0 if i == j else 0.0 for j in range(m)] for i in range(m)]
        with st.expander(f"Decisión: {a}", expanded=True):
            df = st.data_editor(pd.DataFrame(previa, index=estados, columns=estados), width="stretch",
                                key=f"mat_{kk}_{a}_{m}")
            matrices[a] = [[a_numero(v) for v in fila] for fila in df.values.tolist()]
    return {"estados": estados, "acciones": acciones, "costos_accion": [a_numero(v) for v in ed_c["Costo"]],
            "beneficio": [a_numero(v) for v in ed["Beneficio anual"]],
            "venta": [a_numero(v) for v in ed["Valor final (venta)"]], "matrices": matrices,
            "anios": int(anios), "tasa": float(tasa), "inicial": inicial}


def _resolver_markov(d):
    estados, acciones = d["estados"], d["acciones"]
    m, k = len(estados), len(acciones)
    recompensa = [[d["beneficio"][i] - d["costos_accion"][a] for a in range(k)] for i in range(m)]
    r = decision_markov(estados, acciones, [d["matrices"][a] for a in acciones], recompensa, d["venta"],
                        d["anios"], d["tasa"], estados.index(d["inicial"]))
    st.subheader("Fase de análisis (recursividad hacia atrás)")
    st.caption(f"fₙ(i) = máx_a {{ beneficio(i) − costo(a) + α·Σⱼ P(j | i, a)·fₙ₊₁(j) }}, con α = 1/(1 + tasa) = "
               f"{r['alfa']:.4f} y f al final del horizonte = valor de venta.")
    for t in r["tablas"]:
        st.markdown(f"**Año {t['etapa']}**")
        st.dataframe(_tabla_etapa(t["filas"], list(range(k)), lambda f: estados[f["estado"]], "Estado",
                                  "Decisión óptima", lambda a: acciones[a], lambda a: acciones[a]),
                     hide_index=True, width="stretch")
    st.subheader("Fase de decisión")
    st.metric(f"Valor esperado óptimo desde el estado «{d['inicial']}»", _num(r["valor"]))
    politica = pd.DataFrame([[acciones[a] for a in fila] for fila in r["politica"]], columns=estados,
                            index=[f"Año {n + 1}" for n in range(d["anios"])])
    politica.index.name = "Política óptima"
    st.dataframe(politica, width="stretch")
    st.caption("Los valores esperados están en la unidad de las cifras ingresadas (por ejemplo, dólares).")


# ---------------------------------------------------------------- Registro de modelos: (editor, resolvedor)
_MODELOS = {
    M_RUTA: (_editar_ruta, _resolver_ruta),
    M_MOCHILA: (_editar_mochila, _resolver_mochila),
    M_ASIGNACION: (_editar_asignacion, _resolver_asignacion),
    M_FUERZA: (_editar_fuerza, _resolver_fuerza),
    M_REPOSICION: (_editar_reposicion, _resolver_reposicion),
    M_FRACASO: (_editar_fracaso, _resolver_fracaso),
    M_LECHE: (_editar_leche, _resolver_leche),
    M_URNA: (_editar_urna, _resolver_urna),
    M_APUESTA: (_editar_apuesta, _resolver_apuesta),
    M_MARKOV: (_editar_markov, _resolver_markov),
}
