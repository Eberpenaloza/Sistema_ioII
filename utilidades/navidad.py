# From Uiverse.io by Vosoone - https://uiverse.io/Vosoone/empty-rat-97
# MIT License, Copyright (c) Vosoone (Vosoone)
"""Modo navideño: guirnalda de luces, nieve cayendo y estilo 3D de la interfaz.

Las luces están adaptadas del loader de Uiverse.io (Vosoone, MIT): una bombilla
por tramo sobre una curva de Bézier que cubre todo el ancho de la pantalla.
La nieve se dibuja en un canvas inyectado en la página, porque el HTML de
st.markdown no ejecuta scripts.
"""
import functools

import streamlit as st
import streamlit.components.v1 as components

# ------------------------------------------------------------------ guirnalda
_PALETA = (
    ("#ff5a5a", "#3a1a1a"),
    ("#ffd966", "#3d2f0b"),
    ("#7fe08a", "#0f2c1a"),
    ("#6fb3ff", "#0d2236"),
    ("#ff6bd6", "#3a1024"),
    ("#ffd1a3", "#3d2712"),
    ("#9effb8", "#0f2e1c"),
)

_ANCHO, _ALTO = 1600, 120
_P0, _P1, _P2, _P3 = (0, 26), (430, 2), (1170, 54), (1600, 26)
_LUCES = 13

_CSS_TOGGLE = """
<style>
/* Interruptor flotante en la esquina superior derecha */
.st-key-xn-toggle{position:fixed;top:4.2rem;right:1rem;z-index:1000001;width:auto;
  background:#fff;border:1px solid rgba(20,30,50,.14);border-radius:999px;
  padding:.34rem .62rem;box-shadow:0 6px 18px rgba(20,30,50,.2)}
.st-key-xn-toggle [data-testid="stWidgetLabel"]{display:none}
/* Colores del switch */
.st-key-xn-toggle [data-testid="stCheckbox"] label > div:first-of-type{
  background:#c3c9d3 !important;transition:background .15s ease}
.st-key-xn-toggle [data-testid="stCheckbox"] label:has(input:checked) > div:first-of-type{
  background:#CE4B49 !important}
.st-key-xn-toggle [data-testid="stCheckbox"] label > div:nth-of-type(2) > div:first-of-type{
  background:#fff !important;box-shadow:0 1px 3px rgba(0,0,0,.4)}
</style>
"""

_CSS_NIEVE = """
<style>
/* Fondo de pagina: el tema base es crema para que la tabla tambien lo sea */
[data-testid="stApp"], [data-testid="stAppViewContainer"]{background:#e8e8e8 !important}
[data-testid="stHeader"]{background:transparent !important}
/* ---------------- Cards 3D navideñas ---------------- */
/* 3D: borde oscuro + sombra solida del mismo color mas oscuro */
[role="tabpanel"]{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:18px !important;
  box-shadow:12px 8px 0 0 #A33A38, 12px 8px 0 3px #2A2622, 0 18px 26px rgba(40,35,25,.16) !important;
  padding:16px 18px !important;position:relative;z-index:1}
/* Solo se aplana la esquina donde entra la pestaña activa */
[data-testid="stTabs"]:has([data-testid="stTab"][data-key="0"][aria-selected="true"]) [role="tabpanel"]{
  border-top-left-radius:0 !important}
[data-testid="stDataFrame"]{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:14px !important;
  box-shadow:10px 7px 0 0 #93a20f, 10px 7px 0 3px #2A2622, 0 15px 22px rgba(40,35,25,.14) !important;
  position:relative;overflow:visible !important}
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"],
[data-testid="stExpander"]{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:16px !important;
  box-shadow:9px 7px 0 0 #d9cdb2, 9px 7px 0 3px #2A2622, 0 16px 24px rgba(40,35,25,.16) !important}
[data-testid="stMetric"]{
  background:#CE4B49 !important;border:3px solid #2A2622 !important;border-radius:14px !important;
  box-shadow:8px 6px 0 0 #8E2F2E, 8px 6px 0 3px #2A2622 !important;padding:10px 14px !important}
[data-testid="stMetric"] *{color:#FFF6E9 !important}
[data-testid="stExpander"] summary{border-radius:13px !important}

/* Detalle de esquina: 3 lineas entre la card y su sombra */
[data-testid="stDataFrame"] > div[data-testid="stDataFrameResizable"]{border-radius:11px;overflow:hidden}
[data-testid="stDataFrame"]::after{
  content:"";position:absolute;right:-14.83px;bottom:-8.75px;width:17.13px;height:15.34px;
  pointer-events:none;z-index:3;
  background:url("data:image/svg+xml,%3Csvg%20xmlns%3D'http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg'%20viewBox%3D'0%200%2017.13%2015.34'%3E%3Cg%20stroke%3D'%232A2622'%20stroke-width%3D'2.2'%20stroke-linecap%3D'butt'%3E%3Cline%20x1%3D'4.59'%20y1%3D'0.00'%20x2%3D'17.13'%20y2%3D'8.78'%2F%3E%3Cline%20x1%3D'2.77'%20y1%3D'3.61'%20x2%3D'15.23'%20y2%3D'12.33'%2F%3E%3Cline%20x1%3D'0.00'%20y1%3D'6.55'%20x2%3D'12.54'%20y2%3D'15.34'%2F%3E%3C%2Fg%3E%3C%2Fsvg%3E") no-repeat;background-size:100% 100%}
[role="tabpanel"]::after,
[data-testid="stVerticalBlockBorderWrapper"]::after,
[data-testid="stForm"]::after{
  content:"";position:absolute;right:-16.37px;bottom:-7.76px;width:18.99px;height:16.36px;
  pointer-events:none;z-index:2;
  background:url("data:image/svg+xml,%3Csvg%20xmlns%3D'http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg'%20viewBox%3D'0%200%2018.99%2016.36'%3E%3Cg%20stroke%3D'%232A2622'%20stroke-width%3D'2.2'%20stroke-linecap%3D'butt'%3E%3Cline%20x1%3D'4.44'%20y1%3D'0.00'%20x2%3D'18.99'%20y2%3D'9.70'%2F%3E%3Cline%20x1%3D'2.59'%20y1%3D'3.58'%20x2%3D'17.09'%20y2%3D'13.24'%2F%3E%3Cline%20x1%3D'0.00'%20y1%3D'6.66'%20x2%3D'14.55'%20y2%3D'16.36'%2F%3E%3C%2Fg%3E%3C%2Fsvg%3E") no-repeat;background-size:100% 100%}

/* Pestañas: boton 3D con su propia sombra del mismo color */
[data-testid="stTabs"] [role="tablist"]{
  gap:10px;border-bottom:0 !important;padding-bottom:0 !important;
  position:relative;z-index:8;align-items:flex-end;overflow:visible !important}
[data-testid="stTab"]{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;
  border-radius:13px !important;padding:5px 15px !important;
  box-shadow:4px 4px 0 0 #d9cdb2, 4px 4px 0 2px #2A2622;color:#2A2622 !important;font-weight:700}
/* Las inactivas quedan elevadas; la activa baja y se apoya en el panel */
[data-testid="stTab"]:not([aria-selected="true"]){transform:translateY(-9px)}
/* La activa no se pinta: solo se funde con el panel (sin borde inferior ni sombra) */
[data-testid="stTab"][aria-selected="true"]{
  background:#FDF5E3 !important;
  border:3px solid #2A2622 !important;
  border-bottom:0 !important;
  margin-bottom:-3px;position:relative;z-index:9;box-shadow:none !important;
  border-radius:13px 13px 5px 5px !important;
  padding-bottom:9px !important}
/* La primera pestaña continua el borde izquierdo del panel */
[data-testid="stTab"][aria-selected="true"][data-key="0"]{
  border-bottom-left-radius:0 !important}
/* Oculta el indicador de seleccion nativo */
[data-testid="stTab"] [class*="SelectionIndicator"]{display:none !important}
/* Controles con el mismo 3D: select, inputs, botones y desplegables */
[data-testid="stSelectbox"] div[role="group"],
[data-testid="stMultiSelect"] div[role="group"]{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:12px !important;
  box-shadow:5px 4px 0 0 #d9cdb2, 5px 4px 0 2px #2A2622 !important;color:#2A2622 !important}
[data-testid="stTextInputRootElement"]{
  background:transparent !important;overflow:visible !important;padding:2px 4px 7px 0 !important}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:12px !important;
  box-shadow:5px 4px 0 0 #d9cdb2, 5px 4px 0 2px #2A2622 !important;color:#2A2622 !important}
/* Contenedor nativo: sin fondo y sin recortar la sombra */
[data-testid="stNumberInputContainer"]{
  background:transparent !important;overflow:visible !important;
  padding:2px 4px 7px 0 !important}
[data-testid="stNumberInput"] button{margin:0 0 0 7px !important;height:30px !important;align-self:center !important;
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:10px !important;
  box-shadow:4px 3px 0 0 #d9cdb2, 4px 3px 0 2px #2A2622 !important}
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"],
button[kind="secondary"]{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:12px !important;
  box-shadow:6px 5px 0 0 #d9cdb2, 6px 5px 0 2px #2A2622 !important;color:#2A2622 !important;font-weight:700 !important}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"],
button[kind="primary"]{
  background:#CE4B49 !important;border:3px solid #2A2622 !important;border-radius:12px !important;
  box-shadow:6px 5px 0 0 #8e2f2e, 6px 5px 0 2px #2A2622 !important;color:#FFF6E9 !important;font-weight:700 !important}
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-primary"]:hover{
  transform:translateY(1px);box-shadow:0 4px 0 #d9cdb2 !important}
/* Desplegables abiertos */
[role="listbox"], [data-baseweb="popover"] ul{
  background:#FDF5E3 !important;border:3px solid #2A2622 !important;border-radius:12px !important;
  box-shadow:0 6px 0 #d9cdb2 !important}
[role="option"]:hover, [role="listbox"] li:hover{background:#E9F5B0 !important}

/* Anclaje para los detalles de esquina */
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMetric"],
[data-testid="stExpander"],
[data-testid="stForm"],
[data-testid="stDataFrame"],
[data-testid="stTab"]{position:relative}

/* ---------------- Guirnalda ---------------- */
.xn-lights{position:fixed;top:0;left:0;right:0;z-index:1000000;pointer-events:none}
.xn-lights svg{display:block;width:100%;height:auto}
.xn-wire-wrap{transform-origin:50% 0;animation:xn-sway 6.8s ease-in-out infinite}
.xn-wire{fill:none;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}
.xn-wire-shadow{opacity:.16;filter:blur(3px)}
.xn-socket{fill:#2f353a;stroke:#1a1e22;stroke-width:.8}
.xn-hanger{stroke:#1a1e22;stroke-width:2.5;stroke-linecap:round;
  transform-box:fill-box;transform-origin:50% 0;animation:xn-hanger-sway 7.2s ease-in-out infinite}
.xn-bulb{filter:drop-shadow(0 4px 7px rgba(0,0,0,.28))}
.xn-glass{fill:var(--off);animation:xn-blink var(--dur,2.6s) var(--delay,0s) infinite ease-in-out}
.xn-glow{fill:var(--on);opacity:.42;filter:blur(7px);pointer-events:none}
.xn-sheen{fill:url(#xnGlass);pointer-events:none}
@keyframes xn-blink{
  0%{fill:var(--off);filter:none;opacity:1}
  6%{fill:var(--on);filter:drop-shadow(0 0 7px var(--on));opacity:1}
  18%{fill:var(--on);filter:drop-shadow(0 0 13px var(--on));opacity:1}
  35%{fill:var(--off);filter:none;opacity:.94}
  60%{fill:var(--off);filter:none;opacity:.96}
  80%{fill:var(--on);filter:drop-shadow(0 0 9px var(--on));opacity:1}
  100%{fill:var(--off);filter:none;opacity:.97}
}
@keyframes xn-sway{0%,100%{transform:rotate(0)}25%{transform:rotate(-.35deg)}75%{transform:rotate(.3deg)}}
@keyframes xn-hanger-sway{0%,100%{transform:rotate(0)}25%{transform:rotate(-1deg)}50%{transform:rotate(0)}75%{transform:rotate(.9deg)}}
@media (prefers-reduced-motion: reduce){
  .xn-wire-wrap,.xn-hanger,.xn-glass{animation:none}
}
</style>
"""

# ------------------------------------------------------------------ nieve (JS)
_JS_NIEVE = """
<script>
(function () {
  const ACTIVO = __ACTIVO__;
  const doc = window.parent.document;
  const WIN = window.parent;
  const KEY = "__xnSnowFall";

  if (!WIN[KEY]) {
    WIN[KEY] = { canvas: null, raf: null, copos: [], ultimo: 0, acumulado: 0, activo: false };
  }
  const S = WIN[KEY];

  function parar() {
    if (S.raf) { WIN.cancelAnimationFrame(S.raf); S.raf = null; }
    if (S.canvas && S.canvas.parentNode) S.canvas.parentNode.removeChild(S.canvas);
    S.canvas = null; S.copos.length = 0; S.activo = false;
  }

  if (!ACTIVO) { parar(); return; }
  if (S.activo) { return; }

  const canvas = doc.createElement("canvas");
  canvas.id = "xn-snow-canvas";
  canvas.style.cssText =
    "position:fixed;left:0;top:0;width:100vw;height:100vh;pointer-events:none;z-index:999998";
  doc.body.appendChild(canvas);
  S.canvas = canvas;
  S.activo = true;
  const ctx = canvas.getContext("2d", { alpha: true, desynchronized: true });

  // La nieve es difusa: 1.5x de densidad alcanza
  const DPR = Math.min(1.5, WIN.devicePixelRatio || 1);
  const FPS = 30;
  const PASO = 1000 / FPS;
  let ancho = WIN.innerWidth, alto = WIN.innerHeight;

  function medir() {
    ancho = WIN.innerWidth; alto = WIN.innerHeight;
    canvas.width = Math.floor(ancho * DPR);
    canvas.height = Math.floor(alto * DPR);
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }
  medir();
  WIN.addEventListener("resize", medir);

  // Copo pre-renderizado: por frame solo drawImage
  const SP = 24;
  const sprite = doc.createElement("canvas");
  sprite.width = sprite.height = SP;
  const sc = sprite.getContext("2d");
  const gr = sc.createRadialGradient(SP * 0.42, SP * 0.4, 0, SP / 2, SP / 2, SP / 2);
  gr.addColorStop(0, "rgba(255,255,255,1)");
  gr.addColorStop(0.55, "rgba(255,255,255,0.9)");
  gr.addColorStop(1, "rgba(255,255,255,0)");
  sc.fillStyle = gr;
  sc.beginPath();
  sc.arc(SP / 2, SP / 2, SP / 2 - 1, 0, 6.2832);
  sc.fill();

  // Cantidad proporcional al area de pantalla
  const area = ancho * alto;
  const escala = Math.min(1.3, Math.max(0.55, Math.sqrt(area / (1440 * 900))));

  const CAPAS = [
    { n: 24, rmin: 2.5, rmax: 4.5, vmin: 22, vmax: 34, alfa: 0.45, amp: 10 },
    { n: 18, rmin: 4.5, rmax: 7.5, vmin: 14, vmax: 24, alfa: 0.72, amp: 18 },
    { n: 10, rmin: 8, rmax: 12, vmin: 9, vmax: 16, alfa: 0.95, amp: 26 }
  ];

  S.copos = [];
  for (let k = 0; k < CAPAS.length; k++) {
    const c = CAPAS[k];
    const n = Math.max(4, Math.round(c.n * escala));
    for (let i = 0; i < n; i++) {
      S.copos.push({
        capa: k,
        r: c.rmin + Math.random() * (c.rmax - c.rmin),
        v: c.vmin + Math.random() * (c.vmax - c.vmin),
        x: Math.random() * ancho,
        y: Math.random() * alto,
        fase: Math.random() * 6.283,
        amp: c.amp
      });
    }
  }

  function cuadro(ts) {
    if (!S.activo) return;
    S.raf = WIN.requestAnimationFrame(cuadro);

    acumulado(ts);
  }

  function acumulado(ts) {
    if (!S.ultimo) { S.ultimo = ts; S.acumulado = 0; return; }
    S.acumulado += ts - S.ultimo;
    S.ultimo = ts;
    if (S.acumulado < PASO) return;          // limita a 30 fps
    const dt = Math.min(0.1, S.acumulado / 1000);
    S.acumulado = 0;

    ctx.clearRect(0, 0, ancho, alto);
    let capa = -1;
    for (let i = 0; i < S.copos.length; i++) {
      const c = S.copos[i];
      c.y += c.v * dt;
      c.x += Math.sin(ts / 950 + c.fase) * c.amp * dt;
      if (c.y > alto + 24) { c.y = -24; c.x = Math.random() * ancho; }
      if (c.x < -28) c.x = ancho + 20; else if (c.x > ancho + 28) c.x = -20;
      if (c.capa !== capa) { capa = c.capa; ctx.globalAlpha = CAPAS[capa].alfa; }
      ctx.drawImage(sprite, c.x - c.r, c.y - c.r, c.r * 2, c.r * 2);
    }
    ctx.globalAlpha = 1;
  }

  // Se detiene cuando la pestaña no esta visible
  function visibilidad() {
    if (doc.hidden) {
      if (S.raf) { WIN.cancelAnimationFrame(S.raf); S.raf = null; }
    } else if (!S.raf) {
      S.ultimo = 0; S.acumulado = 0;
      S.raf = WIN.requestAnimationFrame(cuadro);
    }
  }
  doc.addEventListener("visibilitychange", visibilidad);
  WIN.addEventListener("beforeunload", parar);

  S.raf = WIN.requestAnimationFrame(cuadro);
})();
</script>
"""


def _bezier(t, p0, p1, p2, p3):
    """Punto de una curva de Bézier cúbica para el parámetro t."""
    u = 1 - t
    return (
        u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
        u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
    )


@functools.lru_cache(maxsize=1)
def _guirnalda() -> str:
    """Guirnalda con una bombilla por tramo sobre una curva de todo el ancho."""
    camino = f"M{_P0[0]} {_P0[1]} C {_P1[0]} {_P1[1]}, {_P2[0]} {_P2[1]}, {_P3[0]} {_P3[1]}"
    bombillas = []
    for i in range(_LUCES):
        t = 0.04 + i * (0.92 / (_LUCES - 1))
        x, y = _bezier(t, _P0, _P1, _P2, _P3)
        largo = 14 + (i * 5) % 18
        rx, ry = 17 + i % 3, 24 + i % 3
        encendido, apagado = _PALETA[i % len(_PALETA)]
        dur, demora = 1.9 + (i * 0.37) % 1.3, (i * 0.23) % 1.2
        bombillas.append(
            f'<g transform="translate({x:.1f},{y + largo:.1f})">'
            f'<line class="xn-hanger" x1="0" y1="-{largo}" x2="0" y2="-5"/>'
            f'<rect class="xn-socket" x="-12" y="-10" width="24" height="11" rx="3"/>'
            f'<g class="xn-bulb" transform="translate(0,9)" '
            f'style="--on:{encendido};--off:{apagado};--dur:{dur:.2f}s;--delay:{demora:.2f}s">'
            f'<ellipse class="xn-glass" cx="0" cy="0" rx="{rx}" ry="{ry}"/>'
            f'<ellipse class="xn-glow" cx="0" cy="-2" rx="{rx - 2}" ry="{ry - 4}"/>'
            f'<ellipse class="xn-sheen" cx="0" cy="0" rx="{rx}" ry="{ry}"/>'
            f"</g></g>"
        )
    return (
        '<div class="xn-lights" aria-hidden="true">'
        f'<svg viewBox="0 0 {_ANCHO} {_ALTO}" preserveAspectRatio="xMidYMin meet" '
        'xmlns="http://www.w3.org/2000/svg"><defs>'
        '<linearGradient id="xnWire" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0%" stop-color="#3a4046"/><stop offset="50%" stop-color="#4a5158"/>'
        '<stop offset="100%" stop-color="#2b3035"/></linearGradient>'
        '<linearGradient id="xnStripe" x1="0" x2="1">'
        '<stop offset="0%" stop-color="rgba(255,255,255,0.10)"/>'
        '<stop offset="50%" stop-color="rgba(255,255,255,0.24)"/>'
        '<stop offset="100%" stop-color="rgba(255,255,255,0.08)"/></linearGradient>'
        '<radialGradient id="xnGlass" cx="35%" cy="28%" r="78%">'
        '<stop offset="0%" stop-color="#ffffff" stop-opacity=".8"/>'
        '<stop offset="42%" stop-color="#ffffff" stop-opacity=".16"/>'
        '<stop offset="100%" stop-color="#000000" stop-opacity=".22"/></radialGradient></defs>'
        '<g class="xn-wire-wrap">'
        f'<path class="xn-wire xn-wire-shadow" d="{camino}" stroke="#000" stroke-width="11" fill="none"/>'
        f'<path class="xn-wire" d="{camino}" stroke="url(#xnWire)"/>'
        f'<path d="{camino}" stroke="url(#xnStripe)" stroke-width="1.6" fill="none" '
        'stroke-linecap="round" opacity=".9" transform="translate(0,-1.6)"/></g>'
        f'{"".join(bombillas)}</svg></div>'
    )


def toggle_navidad() -> bool:
    """Dibuja el interruptor del modo navideño en la esquina superior derecha.

    Con ?navidad=1 en la URL el modo arranca encendido (útil para compartir el enlace).
    """
    st.markdown(_CSS_TOGGLE, unsafe_allow_html=True)
    if "modo_navideno" not in st.session_state and st.query_params.get("navidad") == "1":
        st.session_state["modo_navideno"] = True
    with st.container(key="xn-toggle"):
        return st.toggle("Modo navideño", key="modo_navideno", label_visibility="collapsed")


def nieve(activo: bool) -> None:
    """Activa o desactiva la nieve del canvas (se limpia sola al apagarse)."""
    components.html(
        _JS_NIEVE.replace("__ACTIVO__", "true" if activo else "false"),
        height=0,
        scrolling=False,
    )


def aplicar_modo_navideno() -> None:
    """Inyecta el CSS del modo navideño (la nieve va por canvas)."""
    st.markdown(_CSS_NIEVE, unsafe_allow_html=True)
