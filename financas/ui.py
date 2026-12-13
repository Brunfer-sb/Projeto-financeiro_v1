"""Tema visual (estilo app mobile) e componentes HTML.

Estrutura: cabeçalho em degradê, cartão flutuante sobreposto, listas com ícones
em círculos, anéis de progresso e menu inferior fixo.
"""
from __future__ import annotations

from html import escape

AZUL, LARANJA, VERDE, AMBAR, VERMELHO = "#2563eb", "#f47230", "#0f9d58", "#e39a00", "#d93a3a"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{
  --ink:#111827; --ink2:#5b6475; --ink3:#9099a8; --line:#e8ebf3; --bg:#f2f4fa; --card:#fff;
  --b1:#0a2463; --b2:#1d4ed8; --b3:#4f8bff; --grad:linear-gradient(140deg,#0a2463 0%,#1d4ed8 58%,#4f8bff 100%);
  --green:#0f9d58; --green-l:#e6f6ee; --amber:#b87800; --amber-l:#fff3d6; --red:#d93a3a; --red-l:#fdeaea;
  --blue-l:#e8f0ff; --gray-l:#eceff6; --orange-l:#fff0e4; --violet-l:#efeaff;
  --sh:0 1px 2px rgba(15,30,80,.04), 0 6px 18px rgba(15,30,80,.07);
}
html, body, [class*="css"], .stApp {font-family:'Inter',-apple-system,'Segoe UI',sans-serif !important; color:var(--ink);}
.stApp {background:var(--bg);}
#MainMenu, footer, [data-testid="stDecoration"], header[data-testid="stHeader"], [data-testid="stToolbar"] {display:none !important;}
.block-container {max-width:480px !important; padding:0 1rem 7.5rem !important;}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display:none !important;}

/* ---------- cabeçalho em degradê ---------- */
.hero {position:relative; overflow:hidden; background:var(--grad); color:#fff; margin:-1rem -1rem 0; padding:1.5rem 1.3rem 4.4rem; border-radius:0 0 32px 32px;}
.hero::before {content:""; position:absolute; width:260px; height:260px; right:-90px; top:-110px; border-radius:50%; background:rgba(255,255,255,.09);}
.hero::after {content:""; position:absolute; width:170px; height:170px; left:-60px; bottom:-90px; border-radius:50%; background:rgba(255,255,255,.07);}
.hero > * {position:relative; z-index:1;}
.hero.sm {padding:1.5rem 1.3rem 1.7rem; margin-bottom:.3rem;}
.hero .top {display:flex; justify-content:space-between; align-items:center; margin-bottom:1.1rem;}
.hero .eyebrow {font-size:.78rem; font-weight:500; opacity:.8; letter-spacing:.02em;}
.hero .pill {font-size:.72rem; font-weight:600; background:rgba(255,255,255,.16); padding:.3rem .7rem; border-radius:999px; border:1px solid rgba(255,255,255,.18);}
.hero .lbl {font-size:.82rem; opacity:.82; font-weight:500;}
.hero .big {font-size:2.3rem; font-weight:800; letter-spacing:-.03em; margin:.1rem 0 .9rem; font-variant-numeric:tabular-nums;}
.hero h1 {color:#fff !important; font-size:1.55rem !important; font-weight:800 !important; letter-spacing:-.02em; margin:0 !important; padding:0 !important;}
.hero .subt {opacity:.82; font-size:.88rem; margin-top:.2rem;}
.glass-row {display:flex; gap:.6rem;}
.glass {flex:1; background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.2); border-radius:16px; padding:.6rem .8rem; backdrop-filter:blur(6px);}
.glass .g1 {font-size:.7rem; opacity:.85; font-weight:500; display:flex; align-items:center; gap:.35rem;}
.glass .g2 {font-size:1.02rem; font-weight:700; margin-top:.1rem; font-variant-numeric:tabular-nums;}
.dot {width:8px; height:8px; border-radius:50%; display:inline-block;}

/* ---------- cartão flutuante ---------- */
.float {position:relative; z-index:2; background:var(--card); border-radius:22px; margin:-2.5rem 0 1.1rem; padding:.95rem .5rem; box-shadow:0 10px 30px rgba(15,30,80,.13); display:grid; grid-template-columns:repeat(3,1fr);}
.float > div {padding:0 .7rem; text-align:center;}
.float > div + div {border-left:1px solid var(--line);}
.float .k {font-size:.68rem; font-weight:600; color:var(--ink3); text-transform:uppercase; letter-spacing:.05em;}
.float .v {font-size:1.02rem; font-weight:700; margin-top:.15rem; font-variant-numeric:tabular-nums; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.float .d {font-size:.68rem; color:var(--ink2); margin-top:.1rem;}

/* ---------- títulos de seção ---------- */
h2, h3 {font-size:1.02rem !important; font-weight:700 !important; letter-spacing:-.01em; text-transform:none !important; color:var(--ink) !important; margin:1.5rem 0 .65rem !important; padding:0 !important;}
.sec {display:flex; justify-content:space-between; align-items:baseline; margin:1.5rem 0 .65rem;}
.sec b {font-size:1.02rem; font-weight:700; letter-spacing:-.01em;}
.sec span {font-size:.78rem; color:var(--ink2);}

/* ---------- itens de lista com ícone ---------- */
.item {display:flex; align-items:center; gap:.8rem; background:var(--card); border-radius:18px; padding:.7rem .85rem; margin-bottom:.55rem; box-shadow:var(--sh);}
.ic {width:44px; height:44px; border-radius:15px; display:flex; align-items:center; justify-content:center; font-size:1.2rem; flex:none; background:var(--blue-l);}
.ic.laranja {background:var(--orange-l);} .ic.verde {background:var(--green-l);} .ic.vermelho {background:var(--red-l);}
.ic.roxo {background:var(--violet-l);} .ic.cinza {background:var(--gray-l);} .ic.ambar {background:var(--amber-l);}
.item .mid {flex:1; min-width:0;}
.item .t {font-weight:600; font-size:.93rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.item .s {color:var(--ink2); font-size:.76rem; margin-top:.08rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.item .r {text-align:right; flex:none; min-width:96px;}
.item .a {font-weight:700; font-size:.95rem; font-variant-numeric:tabular-nums;}
.item .as {font-size:.72rem; color:var(--ink2); margin-top:.08rem;}
.minibar {height:5px; background:var(--gray-l); border-radius:999px; overflow:hidden; margin-top:.4rem;}
.minibar > div {height:100%; border-radius:999px;}

/* ---------- cartões (metas, dívidas) ---------- */
.card {background:var(--card); border-radius:20px; padding:.95rem 1rem; margin:0 0 .75rem; box-shadow:var(--sh);}
.card .row {display:flex; justify-content:space-between; align-items:center; gap:.8rem;}
.card .t {font-weight:700; font-size:1rem;}
.card .m {color:var(--ink2); font-size:.8rem; margin-top:.12rem;}
.card .big {font-size:1.2rem; font-weight:800; letter-spacing:-.01em; font-variant-numeric:tabular-nums;}
.card .foot {display:flex; justify-content:space-between; gap:.5rem; margin-top:.7rem; padding-top:.65rem; border-top:1px dashed var(--line); font-size:.78rem; color:var(--ink2);}
.card .foot b {color:var(--ink);}
.ring {--p:0; --c:#2563eb; position:relative; width:62px; height:62px; flex:none; border-radius:50%; background:conic-gradient(var(--c) calc(var(--p) * 1%), #e6eaf5 0); display:flex; align-items:center; justify-content:center;}
.ring span {width:48px; height:48px; border-radius:50%; background:#fff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:.8rem;}
.right {text-align:right;}

/* ---------- alertas ---------- */
.alerta {display:flex; gap:.7rem; align-items:flex-start; border-radius:16px; padding:.7rem .85rem; margin-bottom:.5rem; font-size:.86rem; line-height:1.4; background:var(--card); box-shadow:var(--sh);}
.alerta .i {width:26px; height:26px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center; font-size:.78rem; font-weight:800; color:#fff;}
.alerta.critico .i {background:var(--red);} .alerta.atencao .i {background:var(--amber-l); color:var(--amber);}
.alerta.atencao .i {background:#f5b82e; color:#fff;} .alerta.info .i {background:var(--b2);} .alerta.bom .i {background:var(--green);}

/* ---------- selos, barras ---------- */
.bar {height:9px; background:var(--gray-l); border-radius:999px; overflow:hidden; margin:.55rem 0 .4rem;}
.bar > div {height:100%; border-radius:999px;}
.badge {display:inline-flex; align-items:center; font-size:.7rem; font-weight:700; padding:.18rem .6rem; border-radius:999px; white-space:nowrap;}
.badge.ok {background:var(--green-l); color:var(--green);} .badge.warn {background:var(--amber-l); color:var(--amber);}
.badge.bad {background:var(--red-l); color:var(--red);} .badge.info {background:var(--blue-l); color:var(--b2);}
.badge.mute {background:var(--gray-l); color:var(--ink2);}
.chip {display:inline-block; font-size:.7rem; font-weight:700; padding:.08rem .45rem; border-radius:999px; margin-right:.3rem;}
.chip.up-bad,.chip.down-bad {background:var(--red-l); color:var(--red);}
.chip.up-good,.chip.down-good {background:var(--green-l); color:var(--green);}
.chip.neutro {background:var(--gray-l); color:var(--ink2);}
.sub {color:var(--ink2); font-size:.88rem; margin:0 0 1rem;}

/* ---------- controles ---------- */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {border-radius:999px; font-weight:600; border:1px solid var(--line); background:#fff; color:var(--ink); padding:.5rem 1.2rem; box-shadow:var(--sh); transition:all .15s;}
.stButton > button:hover, .stFormSubmitButton > button:hover {border-color:var(--b2); color:var(--b2);}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {background:var(--grad); border:none; color:#fff; box-shadow:0 6px 16px rgba(29,78,216,.32);}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {color:#fff; filter:brightness(1.08);}
div[data-baseweb="input"], div[data-baseweb="select"] > div, div[data-baseweb="textarea"] {border-radius:14px !important; background:#fff !important; border-color:var(--line) !important; box-shadow:var(--sh);}
div[data-testid="stExpander"] {background:var(--card); border:none !important; border-radius:18px; box-shadow:var(--sh); margin-bottom:.7rem; overflow:hidden;}
div[data-testid="stExpander"] summary {font-weight:600; font-size:.92rem;}
div[data-testid="stForm"] {border:none; border-radius:20px; background:#fff; padding:1rem; box-shadow:var(--sh);}
div[data-testid="stDataFrame"], div[data-testid="stDataEditor"] {border-radius:16px; overflow:hidden; box-shadow:var(--sh);}
div[data-testid="stPlotlyChart"] {background:#fff; border-radius:20px; padding:.5rem .3rem .2rem; box-shadow:var(--sh); overflow:hidden;}
div[data-testid="stAlert"] {border-radius:16px;}
div[data-testid="stMetric"] {background:var(--card); border-radius:18px; padding:.75rem .95rem; box-shadow:var(--sh);}
div[data-testid="stMetricLabel"] p {font-size:.72rem; font-weight:600; color:var(--ink2); text-transform:uppercase; letter-spacing:.04em;}
div[data-testid="stMetricValue"] {font-size:1.3rem; font-weight:800;}
div[data-testid="stButtonGroup"] button {border-radius:999px !important; font-size:.8rem; font-weight:600; background:#fff; border:1px solid var(--line); box-shadow:var(--sh);}
div[data-testid="stButtonGroup"] button[data-selected="true"] {background:var(--grad) !important; color:#fff !important; border-color:transparent !important;}
div[data-testid="stButtonGroup"] button[data-selected="true"] p {color:#fff !important;}
label[data-testid="stWidgetLabel"] p {font-size:.8rem; font-weight:600; color:var(--ink2);}

/* ---------- navegação inferior ---------- */
.st-key-bottomnav {position:fixed; bottom:12px; left:50%; transform:translateX(-50%); width:min(456px, calc(100% - 24px)); z-index:1000;
  background:rgba(255,255,255,.97); backdrop-filter:blur(12px); border-radius:26px; padding:.4rem .35rem; box-shadow:0 10px 34px rgba(15,30,80,.22);}
.st-key-bottomnav [data-testid="stHorizontalBlock"] {flex-wrap:nowrap !important; gap:0 !important; align-items:stretch;}
.st-key-bottomnav [data-testid="stColumn"] {min-width:0 !important; flex:1 1 0 !important; width:auto !important;}
.st-key-bottomnav a[data-testid="stPageLink-NavLink"] {width:100%; box-sizing:border-box; flex-direction:column; justify-content:center; align-items:center; gap:.1rem; padding:.42rem 0 .38rem; border-radius:20px; color:var(--ink3); text-align:center; line-height:1.1;}
.st-key-bottomnav a[data-testid="stPageLink-NavLink"] p {font-size:.64rem; font-weight:600; margin:0; color:inherit;}
.st-key-bottomnav a[data-testid="stPageLink-NavLink"] span[data-testid="stIconMaterial"] {font-size:1.45rem; color:inherit;}
.st-key-bottomnav a[data-testid="stPageLink-NavLink"][aria-current="page"] {background:var(--grad); color:#fff; box-shadow:0 6px 14px rgba(29,78,216,.35);}
.st-key-bottomnav a[data-testid="stPageLink-NavLink"][aria-current="page"] p {color:#fff;}

/* links de página fora do menu = botões/azulejos */
a[data-testid="stPageLink-NavLink"] {border-radius:18px;}
.st-key-cta a[data-testid="stPageLink-NavLink"], .st-key-menu a[data-testid="stPageLink-NavLink"] {width:100%; box-sizing:border-box;}
.st-key-cta a[data-testid="stPageLink-NavLink"] {background:var(--grad); color:#fff; justify-content:center; padding:.8rem 1rem; box-shadow:0 8px 20px rgba(29,78,216,.32); border-radius:999px;}
.st-key-cta a[data-testid="stPageLink-NavLink"] p {color:#fff; font-weight:700;}
.st-key-menu a[data-testid="stPageLink-NavLink"] {background:#fff; box-shadow:var(--sh); padding:.95rem 1rem; margin-bottom:.1rem;}
.st-key-menu a[data-testid="stPageLink-NavLink"] p {font-weight:600; font-size:.95rem;}
div[class*="st-key-fxrow"] [data-testid="stHorizontalBlock"] {flex-wrap:nowrap !important; gap:.5rem !important; align-items:center;}
div[class*="st-key-fxrow"] [data-testid="stColumn"] {min-width:0 !important;}
div[class*="st-key-fxrow"] [data-testid="stColumn"]:first-child {flex:1 1 0 !important; width:auto !important;}
div[class*="st-key-fxrow"] [data-testid="stColumn"]:last-child {flex:0 0 auto !important; width:auto !important;}
div[class*="st-key-fxrow"] .item {margin-bottom:0;}
div[class*="st-key-fxrow"] {margin-bottom:.55rem;}
.st-key-bottomnav [data-testid="stPageLink"], .st-key-bottomnav [data-testid="stElementContainer"], .st-key-bottomnav [data-testid="stColumn"] > div {width:100% !important;}
.st-key-menu [data-testid="stPageLink"], .st-key-cta [data-testid="stPageLink"] {width:100% !important;}
.st-key-menu {margin-top:.9rem;}
.st-key-menu [data-testid="stElementContainer"], .st-key-cta [data-testid="stElementContainer"], .st-key-menu [data-testid="stVerticalBlock"] {width:100% !important;}
.st-key-menu [data-testid="stPageLink"], .st-key-cta [data-testid="stPageLink"] {display:block !important;}
.st-key-menu a[data-testid="stPageLink-NavLink"], .st-key-cta a[data-testid="stPageLink-NavLink"] {display:flex !important; width:100% !important;}
.duo {display:grid; grid-template-columns:1fr 1fr; gap:.65rem; margin:.2rem 0 .8rem;}
.duo > div {background:var(--card); border-radius:18px; padding:.8rem .95rem; box-shadow:var(--sh);}
.duo .k {font-size:.7rem; font-weight:600; color:var(--ink3); text-transform:uppercase; letter-spacing:.05em;}
.duo .v {font-size:1.2rem; font-weight:800; margin-top:.15rem; font-variant-numeric:tabular-nums;}
</style>
"""


def css_ativo(n: int) -> str:
    """Destaca o n-ésimo item (1..5) do menu inferior."""
    return (
        "<style>"
        f".st-key-bottomnav [data-testid='stColumn']:nth-child({n}) a[data-testid='stPageLink-NavLink']"
        "{background:linear-gradient(140deg,#0a2463,#1d4ed8 60%,#4f8bff); color:#fff; box-shadow:0 6px 14px rgba(29,78,216,.35);}"
        f".st-key-bottomnav [data-testid='stColumn']:nth-child({n}) a[data-testid='stPageLink-NavLink'] p"
        "{color:#fff !important;}"
        "</style>")


def aplicar(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def cabecalho(st, texto: str, sub: str = "", selo: str = "") -> None:
    pill = f'<span class="pill">{escape(selo)}</span>' if selo else ""
    st.markdown(
        f'<div class="hero sm"><div class="top"><div><h1>{escape(texto)}</h1>'
        f'<div class="subt">{escape(sub)}</div></div>{pill}</div></div>', unsafe_allow_html=True)


titulo = cabecalho  # compatibilidade com chamadas antigas


def secao(st, titulo_: str, direita: str = "") -> None:
    extra = f"<span>{escape(direita)}</span>" if direita else ""
    st.markdown(f'<div class="sec"><b>{escape(titulo_)}</b>{extra}</div>', unsafe_allow_html=True)


# ---------- ícones por categoria ----------
ICONES = {
    "Moradia": ("🏠", "azul"), "Alimentação": ("🍽️", "laranja"), "Transporte": ("🚗", "roxo"),
    "Saúde": ("💊", "vermelho"), "Educação": ("🎓", "azul"), "Lazer": ("🎬", "roxo"),
    "Compras": ("🛍️", "ambar"), "Pets": ("🐾", "laranja"), "Cuidados pessoais": ("💈", "roxo"),
    "Contas e serviços": ("🧾", "cinza"), "Dívidas": ("📉", "vermelho"), "Outras despesas": ("📦", "cinza"),
    "Salário": ("💼", "verde"), "Benefícios": ("🎟️", "verde"), "Renda extra": ("✨", "verde"),
    "Rendimentos": ("📈", "verde"), "Outras receitas": ("💰", "verde"), "Sem categoria": ("❓", "cinza"),
}


def icone_categoria(cat: str) -> tuple[str, str]:
    return ICONES.get(cat, ("💳", "azul"))


def item(icone: str, titulo_: str, sub: str, direita: str, direita_sub: str = "",
         tom: str = "azul", barra_: str = "") -> str:
    return (f'<div class="item"><div class="ic {tom}">{icone}</div>'
            f'<div class="mid"><div class="t">{escape(titulo_)}</div><div class="s">{escape(sub)}</div>{barra_}</div>'
            f'<div class="r"><div class="a">{escape(direita)}</div>'
            f'<div class="as">{direita_sub}</div></div></div>')


def minibar(frac: float, cor: str) -> str:
    return f'<div class="minibar"><div style="width:{max(min(frac, 1), 0) * 100:.0f}%;background:{cor}"></div></div>'


def anel(progresso: float, cor: str) -> str:
    p = max(min(progresso, 1), 0) * 100
    return f'<div class="ring" style="--p:{p:.0f};--c:{cor}"><span>{p:.0f}%</span></div>'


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
