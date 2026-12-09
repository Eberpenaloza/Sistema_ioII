"""Sistema de apoyo a la toma de decisiones Boulevard Import S.A.C. Python + Streamlit + SQLite.

Ejecutar:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Boulevard Import - IO II", layout="wide")

from base_datos import inicializar_base_datos
from modulos.pert_cpm import mostrar_pert_cpm
from modulos.inventarios import mostrar_inventarios
from modulos.teoria_decisiones import mostrar_teoria_decisiones
from modulos.teoria_colas import mostrar_teoria_colas
from modulos.pronosticos import mostrar_pronosticos
from modulos.programacion_dinamica import mostrar_programacion_dinamica

inicializar_base_datos()

st.title("Sistema de apoyo a la toma de decisiones - Boulevard Import S.A.C.")

(pestana_pert, pestana_inventarios, pestana_decisiones, pestana_colas, pestana_pronosticos,
 pestana_dinamica) = st.tabs(
    ["PERT/CPM", "Inventarios", "Teoría de decisiones", "Teoría de colas", "Pronósticos",
     "Programación dinámica"])
with pestana_pert:
    mostrar_pert_cpm()
with pestana_inventarios:
    mostrar_inventarios()
with pestana_decisiones:
    mostrar_teoria_decisiones()
with pestana_colas:
    mostrar_teoria_colas()
with pestana_pronosticos:
    mostrar_pronosticos()
with pestana_dinamica:
    mostrar_programacion_dinamica()
