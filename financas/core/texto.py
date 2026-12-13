"""Utilitários de texto, dinheiro e datas (padrão brasileiro)."""
from __future__ import annotations

import calendar
import math
import re
import unicodedata
from datetime import date, datetime

import pandas as pd


def normalizar(texto: object) -> str:
    """Minúsculas, sem acento e com espaços simples — para comparar descrições."""
    if texto is None or (isinstance(texto, float) and math.isnan(texto)):
        return ""
    s = unicodedata.normalize("NFKD", str(texto))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def parse_valor(bruto: object) -> float | None:
    """Converte '1.234,56', '-1234.56', 'R$ 1.234,56', '(12,00)', '12,00 D' em float."""
    if bruto is None:
        return None
    if isinstance(bruto, (int, float)):
        return None if isinstance(bruto, float) and math.isnan(bruto) else float(bruto)
    s = str(bruto).strip()
    if not s:
        return None
    negativo = False
    if s.startswith("(") and s.endswith(")"):
        negativo, s = True, s[1:-1]
    s_up = s.upper()
    if re.search(r"\s[D]$", s_up):
        negativo, s = True, s[:-1]
    elif re.search(r"\s[C]$", s_up):
        s = s[:-1]
    s = re.sub(r"(?i)r\$|\s", "", s)
    if s.startswith("-"):
        negativo, s = not negativo, s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if s.endswith("-"):
        negativo, s = not negativo, s[:-1]
    if not re.fullmatch(r"[\d.,]+", s or "x"):
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):     # 1.234,56
            s = s.replace(".", "").replace(",", ".")
        else:                                # 1,234.56
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if negativo else v


_FORMATOS_DATA = ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d")


def parse_data(bruto: object) -> date | None:
    if bruto is None:
        return None
    if isinstance(bruto, datetime):
        return bruto.date()
    if isinstance(bruto, date):
        return bruto
    s = str(bruto).strip()
    if not s:
        return None
    s = s.split(" ")[0].split("T")[0]
    for fmt in _FORMATOS_DATA:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def brl(valor: float | None, sinal: bool = False) -> str:
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    txt = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if valor < 0:
        return f"-R$ {txt}"
    return f"{'+' if sinal and valor > 0 else ''}R$ {txt}"


def pct(valor: float | None, casas: int = 0) -> str:
    if valor is None or (isinstance(valor, float) and (math.isnan(valor) or math.isinf(valor))):
        return "—"
    return f"{valor * 100:.{casas}f}%".replace(".", ",")


def somar_meses(d: date, meses: int) -> date:
    total = d.year * 12 + (d.month - 1) + meses
    ano, mes = divmod(total, 12)
    mes += 1
    return date(ano, mes, min(d.day, calendar.monthrange(ano, mes)[1]))


def dia_no_mes(ano: int, mes: int, dia: int) -> date:
    return date(ano, mes, min(dia, calendar.monthrange(ano, mes)[1]))


def meses_entre(inicio: date, fim: date) -> int:
    return (fim.year - inicio.year) * 12 + (fim.month - inicio.month)


MESES_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def rotulo_mes(d: date | pd.Timestamp) -> str:
    return f"{MESES_PT[d.month - 1]}/{str(d.year)[2:]}"


def data_br(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else "—"
