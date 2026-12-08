"""Pestaña de Teoría de colas: datos del caso, medidas de desempeño, probabilidades y costos."""
import sqlite3

import pandas as pd
import streamlit as st

from base_datos import ejecutar, consultar
from .calculos import (MODELOS, SistemaInestable, resolver, probabilidades_n,
                       costos, costos_por_servidores)

UNIDADES = {"hora": 60, "minuto": 1, "día": 1440}  # minutos que tiene cada unidad


def mostrar_teoria_colas():
    caso = _seleccionar_caso()
    datos = _editar_datos(caso)
    if st.button("💾 Guardar caso", key="guardar_cola", type="primary"):
        _guardar_caso(int(caso.id), datos)

    try:
        resultado = resolver(datos["modelo"], datos["lam"], datos["mu"], datos["servidores"],
                             datos["sigma"], datos["poblacion"])
    except SistemaInestable as e:
        st.error(str(e))
        return
    except ValueError as e:
        st.warning(str(e))
        return

    _mostrar_medidas(datos, resultado)
    _mostrar_probabilidades(datos)
    _mostrar_costos(datos, resultado)


# ---------------------------------------------------------------- Datos del caso
def _seleccionar_caso():
    casos = consultar("SELECT * FROM colas")
    c1, c2 = st.columns([3, 2])
    nombre = c1.selectbox("Caso de línea de espera", casos.nombre)
    nuevo = c2.text_input("Nuevo caso", placeholder="Nombre y presione Enter", key="nuevo_caso_cola")
    if nuevo:
        try:
            ejecutar("INSERT INTO colas(nombre,modelo,lam,mu,servidores,sigma,poblacion,unidad,cs,cw,horas) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (nuevo, "M/M/1", 10, 12, 1, 0, 10, "hora", 0, 0, 8))
            st.rerun()
        except sqlite3.IntegrityError:
            c2.warning("Ya existe ese caso.")
    return casos[casos.nombre == nombre].iloc[0]


def _editar_datos(caso):
    k = int(caso.id)
    modelo = st.radio("Modelo", MODELOS, index=MODELOS.index(caso.modelo), horizontal=True, key=f"modelo_{k}")
    unidades = list(UNIDADES)
    unidad = st.selectbox("Unidad de tiempo de λ y μ", unidades, index=unidades.index(caso.unidad),
                          key=f"unidad_{k}")
    c1, c2, c3 = st.columns(3)
    etiqueta_lam = "λ por cliente de la población" if modelo.startswith("M/M/1/N") else "λ: llegadas"
    lam = c1.number_input(f"{etiqueta_lam} (clientes/{unidad})", min_value=0.0, value=float(caso.lam),
                          format="%.4f", key=f"lam_{k}")
    mu = c2.number_input(f"μ: atenciones por servidor (clientes/{unidad})", min_value=0.0,
                         value=float(caso.mu), format="%.4f", key=f"mu_{k}")
    servidores, sigma, poblacion = int(caso.servidores), float(caso.sigma), int(caso.poblacion)
    if modelo == "M/M/s":
        servidores = c3.number_input("s: número de servidores", min_value=1, step=1,
                                     value=max(servidores, 1), key=f"s_{k}")
    elif modelo == "M/G/1":
        sigma = c3.number_input(f"σ: desv. estándar del servicio ({unidad}/cliente)", min_value=0.0,
                                value=sigma, format="%.4f", key=f"sigma_{k}")
    elif modelo.startswith("M/M/1/N"):
        poblacion = c3.number_input("N: tamaño de la población", min_value=1, step=1,
                                    value=max(poblacion, 1), key=f"pob_{k}")
    if modelo != "M/M/s":
        servidores = 1
    return {"modelo": modelo, "unidad": unidad, "lam": lam, "mu": mu, "servidores": int(servidores),
            "sigma": sigma, "poblacion": int(poblacion), "cs": float(caso.cs), "cw": float(caso.cw),
            "horas": float(caso.horas), "id": k}


def _guardar_caso(caso_id, d):
    cs, cw, horas = _costos_actuales(caso_id, d)
    ejecutar("UPDATE colas SET modelo=?,lam=?,mu=?,servidores=?,sigma=?,poblacion=?,unidad=?,cs=?,cw=?,horas=? "
             "WHERE id=?", (d["modelo"], d["lam"], d["mu"], d["servidores"], d["sigma"], d["poblacion"],
                            d["unidad"], cs, cw, horas, caso_id))
    st.success("Guardado en SQLite.")


def _costos_actuales(caso_id, d):
    """Costos tal como están en pantalla (si ya se dibujaron), o los guardados."""
    ss = st.session_state
    return (float(ss.get(f"cs_{caso_id}", d["cs"])), float(ss.get(f"cw_{caso_id}", d["cw"])),
            float(ss.get(f"horas_{caso_id}", d["horas"])))


# ---------------------------------------------------------------- Resultados
def _mostrar_medidas(d, r):
    u = d["unidad"]
    st.subheader("Medidas de desempeño")
    c = st.columns(3)
    c[0].metric("Utilización del sistema (ρ)", f"{r['rho']:.2%}")
    c[1].metric("P₀ (sistema vacío)", f"{r['P0']:.4f}")
    if "P_espera" in r:
        c[2].metric("Prob. de esperar", f"{r['P_espera']:.2%}")
    c = st.columns(4)
    c[0].metric("L: clientes en el sistema", f"{r['L']:.4f}")
    c[1].metric("Lq: clientes en cola", f"{r['Lq']:.4f}")
    c[2].metric(f"W: tiempo en el sistema ({u})", f"{r['W']:.4f}")
    c[3].metric(f"Wq: tiempo en cola ({u})", f"{r['Wq']:.4f}")

    if u != "minuto":
        f = UNIDADES[u]
        st.caption(f"En minutos: W = {r['W'] * f:.2f} min   |   Wq = {r['Wq'] * f:.2f} min")
    st.info(f"Interpretación: el sistema está ocupado el {r['rho']:.1%} del tiempo. En promedio hay "
            f"{r['L']:.2f} clientes en el sistema ({r['Lq']:.2f} en cola) y cada cliente permanece "
            f"{r['W']:.3f} {u} en el sistema, de los cuales {r['Wq']:.3f} {u} son de espera en cola.")
    if d["modelo"] == "M/G/1":
        st.caption("En M/G/1, σ = 1/μ equivale a servicio exponencial (M/M/1) y σ = 0 a servicio constante (M/D/1).")


def _mostrar_probabilidades(d):
    st.subheader("Probabilidad de n clientes en el sistema (Pₙ)")
    if d["modelo"] == "M/G/1":
        st.caption("Pₙ = P₀·ρⁿ solo es exacta con servicio exponencial, por eso no se calcula en M/G/1.")
        return
    n_max = st.slider("Mostrar hasta n =", 1, 30, 10, key=f"nmax_{d['id']}")
    pn = probabilidades_n(d["modelo"], d["lam"], d["mu"], d["servidores"], d["poblacion"], n_max)
    tabla = pd.DataFrame(pn, columns=["n", "Pn"]).assign(**{"Pn acumulada": lambda t: t.Pn.cumsum()})
    c1, c2 = st.columns([2, 3])
    c1.dataframe(tabla.round(4), hide_index=True, width="stretch")
    c2.bar_chart(tabla.set_index("n")["Pn"])


def _mostrar_costos(d, r):
    k = d["id"]
    st.subheader("Costos del sistema")
    c1, c2, c3 = st.columns(3)
    cs = c1.number_input("Cs: costo por servidor por unidad de tiempo (S/)", min_value=0.0, value=d["cs"],
                         key=f"cs_{k}")
    cw = c2.number_input("Cw: costo de espera por cliente por unidad de tiempo (S/)", min_value=0.0,
                         value=d["cw"], key=f"cw_{k}")
    horas = c3.number_input("h: unidades de tiempo que opera el sistema", min_value=0.0, value=d["horas"],
                            key=f"horas_{k}")
    diapositiva = st.checkbox("Usar la fórmula de la diapositiva: Cespera = Cw·S·h·L (multiplica también por S)",
                              key=f"diapo_{k}")
    st.caption("Por defecto: Cespera = Cw·h·L, el costo de espera de los clientes en el sistema; "
               "no depende del número de servidores salvo a través de L.")

    s = d["servidores"]
    total = costos(r["L"], s, cs, cw, horas, diapositiva)
    c = st.columns(3)
    c[0].metric("Costo de servidores", f"S/ {total['C_servidor']:,.2f}")
    c[1].metric("Costo de espera", f"S/ {total['C_espera']:,.2f}")
    c[2].metric("Costo total", f"S/ {total['C_total']:,.2f}")

    if d["modelo"] not in ("M/M/1", "M/M/s"):
        return
    st.markdown("**Número óptimo de servidores (modelo M/M/s)**")
    s_max = st.number_input("Evaluar hasta s =", min_value=1, step=1, value=max(s + 4, 5), key=f"smax_{k}")
    filas = costos_por_servidores(d["lam"], d["mu"], cs, cw, horas, 1, int(s_max), diapositiva)
    if not filas:
        st.warning("Ningún número de servidores hasta ese valor cumple λ < s·μ; aumente s.")
        return
    tabla = pd.DataFrame(filas)
    mejor = tabla.loc[tabla.C_total.idxmin()]
    st.dataframe(tabla.round(4), hide_index=True, width="stretch")
    st.success(f"Número de servidores de menor costo total: s = {int(mejor.Servidores)} "
               f"(S/ {mejor.C_total:,.2f})")
    st.line_chart(tabla.set_index("Servidores")[["C_servidor", "C_espera", "C_total"]])
