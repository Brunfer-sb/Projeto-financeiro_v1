"""Tema visual (CSS) e componentes HTML do app.

Tokens de cor seguem a paleta categórica validada (azul, laranja, ...) e as
cores de status (verde/âmbar/vermelho). Texto nunca usa a cor da série.
"""
from __future__ import annotations

from html import escape

AZUL, LARANJA, VERDE, AMBAR, VERMELHO = "#257de0", "#f47230", "#008a17", "#b97a00", "#c62f30"
TINTA, TINTA2, TINTA3 = "#14181f", "#5b6472", "#8a93a1"
BORDA, FUNDO, SUPERFICIE = "#e6e9ee", "#f4f6f9", "#ffffff"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root{
  --ink:#14181f; --ink2:#5b6472; --ink3:#8a93a1; --line:#e6e9ee; --bg:#f4f6f9; --card:#fff;
  --blue:#257de0; --blue-d:#1757ac; --blue-l:#eaf2fd;
  --green:#008a17; --green-l:#e7f6ea; --amber:#b97a00; --amber-l:#fff4dc;
  --red:#c62f30; --red-l:#fdecec; --gray-l:#eef0f4;
  --shadow:0 1px 2px rgba(20,24,31,.04), 0 4px 14px rgba(20,24,31,.05);
}
html, body, [class*="css"], .stApp {font-family:'Inter',-apple-system,'Segoe UI',sans-serif !important; color:var(--ink);}
.stApp {background:var(--bg);}
#MainMenu, footer, [data-testid="stDecoration"] {visibility:hidden; height:0;}
header[data-testid="stHeader"] {background:rgba(255,255,255,.92); backdrop-filter:blur(8px); border-bottom:1px solid var(--line);}
.block-container {padding:4.4rem 1rem 5rem; max-width:760px;}

/* títulos */
h1 {font-size:1.55rem !important; font-weight:700 !important; letter-spacing:-.02em; color:var(--ink); padding:0 !important; margin:0 0 .15rem !important;}
h2, h3 {font-size:.78rem !important; font-weight:600 !important; letter-spacing:.07em; text-transform:uppercase; color:var(--ink2) !important; margin:1.6rem 0 .6rem !important; padding:0 !important;}
.sub {color:var(--ink2); font-size:.88rem; margin:0 0 1rem;}

/* indicadores */
.kpis {display:grid; grid-template-columns:repeat(2,1fr); gap:.65rem; margin:.4rem 0 .3rem;}
@media (min-width:640px){ .kpis{grid-template-columns:repeat(4,1fr);} }
.kpi {background:var(--card); border:1px solid var(--line); border-radius:14px; padding:.8rem .95rem; box-shadow:var(--shadow); position:relative; overflow:hidden;}
.kpi::before {content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background:var(--accent,var(--blue));}
.kpi .l {font-size:.72rem; font-weight:600; color:var(--ink2); letter-spacing:.04em; text-transform:uppercase;}
.kpi .v {font-size:1.32rem; font-weight:700; letter-spacing:-.02em; margin:.18rem 0 .15rem; font-variant-numeric:tabular-nums; white-space:nowrap;}
.kpi .d {font-size:.74rem; color:var(--ink2);}
.chip {display:inline-block; font-size:.7rem; font-weight:600; padding:.08rem .45rem; border-radius:999px; margin-right:.3rem;}
.chip.up-bad,.chip.down-bad {background:var(--red-l); color:var(--red);}
.chip.up-good,.chip.down-good {background:var(--green-l); color:var(--green);}
.chip.neutro {background:var(--gray-l); color:var(--ink2);}

/* cartões */
.card {background:var(--card); border:1px solid var(--line); border-radius:14px; padding:.85rem 1rem; margin:.1rem 0 .65rem; box-shadow:var(--shadow);}
.card .t {font-weight:600; font-size:.97rem;}
.card .m {color:var(--ink2); font-size:.82rem; margin-top:.1rem;}
.card .big {font-size:1.12rem; font-weight:700; font-variant-numeric:tabular-nums;}
.row {display:flex; justify-content:space-between; align-items:flex-start; gap:.6rem;}
.right {text-align:right; white-space:nowrap;}
.card.compacto {padding:.65rem .9rem;}

/* alertas / insights */
.alerta {display:flex; gap:.6rem; align-items:flex-start; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:.62rem .8rem; margin-bottom:.45rem; font-size:.88rem; line-height:1.35;}
.alerta .i {width:22px; height:22px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center; font-size:.72rem; font-weight:700; color:#fff;}
.alerta.critico .i {background:var(--red);} .alerta.atencao .i {background:#e39a00;}
.alerta.info .i {background:var(--blue);} .alerta.bom .i {background:var(--green);}

/* progresso e status */
.bar {height:8px; background:var(--gray-l); border-radius:999px; overflow:hidden; margin:.55rem 0 .4rem;}
.bar > div {height:100%; border-radius:999px;}
.badge {display:inline-flex; align-items:center; gap:.3rem; font-size:.7rem; font-weight:600; padding:.12rem .55rem; border-radius:999px; white-space:nowrap;}
.badge.ok {background:var(--green-l); color:var(--green);} .badge.warn {background:var(--amber-l); color:var(--amber);}
.badge.bad {background:var(--red-l); color:var(--red);} .badge.info {background:var(--blue-l); color:var(--blue-d);}
.badge.mute {background:var(--gray-l); color:var(--ink2);}

/* controles nativos */
div[data-testid="stMetric"] {background:var(--card); border:1px solid var(--line); border-radius:14px; padding:.7rem .9rem; box-shadow:var(--shadow);}
div[data-testid="stMetricLabel"] p {font-size:.72rem; font-weight:600; letter-spacing:.04em; text-transform:uppercase; color:var(--ink2);}
div[data-testid="stMetricValue"] {font-size:1.3rem; font-weight:700;}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {border-radius:10px; font-weight:600; border:1px solid var(--line); background:#fff; color:var(--ink); padding:.45rem 1rem; transition:all .15s; box-shadow:0 1px 2px rgba(20,24,31,.04);}
.stButton > button:hover, .stFormSubmitButton > button:hover {border-color:var(--blue); color:var(--blue-d);}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {background:var(--blue-d); border-color:var(--blue-d); color:#fff;}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {background:#0f4a96; color:#fff;}
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {border-radius:10px !important; background:#fff !important; border-color:var(--line) !important;}
div[data-testid="stExpander"] {background:var(--card); border:1px solid var(--line) !important; border-radius:14px; box-shadow:var(--shadow); margin-bottom:.65rem;}
div[data-testid="stExpander"] summary {font-weight:600; font-size:.92rem;}
div[data-testid="stForm"] {border:1px solid var(--line); border-radius:14px; background:#fff; padding:1rem;}
div[data-testid="stDataFrame"], div[data-testid="stDataEditor"] {border:1px solid var(--line); border-radius:12px; overflow:hidden;}
div[data-testid="stRadio"] label {font-size:.86rem;}
div[data-testid="stRadio"] div[role="radiogroup"] {gap:.35rem .9rem;}
div[data-testid="stPlotlyChart"] {background:#fff; border:1px solid var(--line); border-radius:14px; padding:.4rem .2rem .2rem; box-shadow:var(--shadow); overflow:hidden;}
div[data-testid="stAlert"] {border-radius:12px;}
hr {border-color:var(--line) !important;}
</style>
"""


def aplicar(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def titulo(st, texto: str, sub: str = "") -> None:
    st.title(texto)
    if sub:
        st.markdown(f'<p class="sub">{escape(sub)}</p>', unsafe_allow_html=True)


def kpi(rotulo: str, valor: str, detalhe: str = "", cor: str = AZUL) -> str:
    return (f'<div class="kpi" style="--accent:{cor}"><div class="l">{escape(rotulo)}</div>'
            f'<div class="v">{escape(valor)}</div><div class="d">{detalhe}</div></div>')


def kpis(itens: list[str]) -> str:
    return f'<div class="kpis">{"".join(itens)}</div>'


def chip_variacao(var: float | None, subir_e_ruim: bool) -> str:
    if var is None:
        return ""
    seta = "▲" if var > 0 else "▼" if var < 0 else "–"
    if abs(var) < 0.005:
        cls = "neutro"
    else:
        ruim = (var > 0) == subir_e_ruim
        cls = f"{'up' if var > 0 else 'down'}-{'bad' if ruim else 'good'}"
    return f'<span class="chip {cls}">{seta} {abs(var) * 100:.0f}%</span>'


def alerta(nivel: str, texto: str) -> str:
    icone = {"critico": "!", "atencao": "!", "info": "i", "bom": "✓"}[nivel]
    return f'<div class="alerta {nivel}"><span class="i">{icone}</span><span>{texto}</span></div>'


def badge(texto: str, tom: str = "mute") -> str:
    return f'<span class="badge {tom}">{escape(texto)}</span>'


def barra(progresso: float, cor: str = AZUL) -> str:
    return f'<div class="bar"><div style="width:{max(min(progresso, 1), 0) * 100:.0f}%;background:{cor}"></div></div>'
