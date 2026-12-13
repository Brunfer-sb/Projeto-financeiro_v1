"""Indicadores do cockpit, calculados em pandas a partir das transações."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import pandas as pd


def montar_df(transacoes: list[dict], categorias: list[dict], contas: list[dict]) -> pd.DataFrame:
    cols = ["id", "data", "descricao", "valor", "conta", "categoria", "subcategoria", "tipo"]
    if not transacoes:
        return pd.DataFrame(columns=cols)
    cat = {c["id"]: c for c in categorias}
    conta = {c["id"]: c["nome"] for c in contas}
    linhas = []
    for t in transacoes:
        c = cat.get(t.get("categoria_id"))
        if c is None:
            nome, sub, tipo = "Sem categoria", "", "receita" if t["valor"] > 0 else "despesa"
        elif c.get("pai_id"):
            pai = cat.get(c["pai_id"], {})
            nome, sub, tipo = pai.get("nome", c["nome"]), c["nome"], c["tipo"]
        else:
            nome, sub, tipo = c["nome"], "", c["tipo"]
        linhas.append({"id": t["id"], "data": pd.Timestamp(t["data"]), "descricao": t["descricao"],
                       "valor": float(t["valor"]), "conta": conta.get(t["conta_id"], "?"),
                       "categoria": nome, "subcategoria": sub, "tipo": tipo})
    return pd.DataFrame(linhas, columns=cols)


def filtrar(df: pd.DataFrame, ini: date, fim: date, contas: list[str] | None = None) -> pd.DataFrame:
    m = (df["data"] >= pd.Timestamp(ini)) & (df["data"] <= pd.Timestamp(fim))
    if contas:
        m &= df["conta"].isin(contas)
    return df[m]


def entradas(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["tipo"] == "receita") & (df["valor"] > 0)]


def saidas(df: pd.DataFrame) -> pd.DataFrame:
    """Despesas reais: só valores negativos em categorias de despesa.

    Transferências ficam de fora. Créditos (valor positivo) em categoria de despesa
    NÃO abatem as saídas: um empréstimo recebido ou um estorno grande escondia gastos reais.
    Eles aparecem separados em `creditos_em_despesa` e geram um aviso."""
    return df[(df["tipo"] == "despesa") & (df["valor"] < 0)]


def creditos_em_despesa(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["tipo"] == "despesa") & (df["valor"] > 0)]


@dataclass
class Resumo:
    entradas: float
    saidas: float
    saldo: float
    taxa_poupanca: float | None
    media_diaria: float
    dias: int
    maior_gasto: dict | None
    sem_categoria: int
    creditos_em_despesa: float = 0.0
    top_categorias: pd.DataFrame = field(default_factory=pd.DataFrame)


def resumo(df: pd.DataFrame, ini: date, fim: date) -> Resumo:
    ent = float(entradas(df)["valor"].sum())
    sai = float(-saidas(df)["valor"].sum())
    dias = max((fim - ini).days + 1, 1)
    gastos = saidas(df)[saidas(df)["valor"] < 0]
    maior = None
    if not gastos.empty:
        r = gastos.loc[gastos["valor"].idxmin()]
        maior = {"descricao": r["descricao"], "valor": -float(r["valor"]),
                 "data": r["data"].date(), "categoria": r["categoria"]}
    top = (saidas(df).groupby("categoria")["valor"].sum().mul(-1)
           .sort_values(ascending=False).reset_index(name="total"))
    top["parte"] = top["total"] / sai if sai > 0 else 0
    return Resumo(ent, sai, ent - sai, (ent - sai) / ent if ent > 0 else None,
                  sai / dias, dias, maior, int((df["categoria"] == "Sem categoria").sum()),
                  float(creditos_em_despesa(df)["valor"].sum()), top)


def por_mes(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["mes", "entradas", "saidas", "saldo"])
    d = df.assign(mes=df["data"].dt.to_period("M").dt.to_timestamp())
    ent = entradas(d).groupby("mes")["valor"].sum()
    sai = -saidas(d).groupby("mes")["valor"].sum()
    out = pd.concat([ent.rename("entradas"), sai.rename("saidas")], axis=1).fillna(0.0)
    out["saldo"] = out["entradas"] - out["saidas"]
    return out.reset_index()


def por_categoria(df: pd.DataFrame, nivel: str = "categoria") -> pd.DataFrame:
    s = saidas(df)
    if nivel == "subcategoria":
        s = s[s["subcategoria"] != ""]
    return (s.groupby(nivel)["valor"].sum().mul(-1).sort_values(ascending=False)
            .reset_index(name="total"))


def periodo_anterior(ini: date, fim: date) -> tuple[date, date]:
    dias = (fim - ini).days + 1
    return ini - pd.Timedelta(days=dias), ini - pd.Timedelta(days=1)


def variacao(atual: float, anterior: float) -> float | None:
    return (atual - anterior) / anterior if anterior else None


def alertas(df_atual: pd.DataFrame, df_ant: pd.DataFrame, r: Resumo) -> list[tuple[str, str]]:
    """Lista de (nível, texto). nível: critico | atencao | info | bom."""
    from .texto import brl, pct
    out: list[tuple[str, str]] = []
    if r.entradas > 0 and r.saidas > r.entradas:
        out.append(("critico", f"Você gastou {brl(r.saidas - r.entradas)} a mais do que recebeu no período."))
    elif r.taxa_poupanca is not None and r.taxa_poupanca >= 0.2:
        out.append(("bom", f"Taxa de poupança de {pct(r.taxa_poupanca)} — acima de 20%."))
    elif r.taxa_poupanca is not None and r.taxa_poupanca < 0.05:
        out.append(("atencao", f"Taxa de poupança de apenas {pct(r.taxa_poupanca)}."))
    if not r.top_categorias.empty:
        t = r.top_categorias.iloc[0]
        out.append(("info", f"Maior categoria: {t['categoria']} com {brl(t['total'])} ({pct(t['parte'])} dos gastos)."))
        atual = por_categoria(df_atual).set_index("categoria")["total"]
        ant = por_categoria(df_ant).set_index("categoria")["total"] if not df_ant.empty else pd.Series(dtype=float)
        subiu = []
        for cat, v in atual.items():
            a = float(ant.get(cat, 0))
            if a > 0 and v - a >= 100 and v / a - 1 >= 0.3:
                subiu.append((v - a, cat, v / a - 1))
        for dif, cat, var in sorted(subiu, reverse=True)[:2]:
            out.append(("atencao", f"{cat} subiu {pct(var)} (+{brl(dif)}) vs. período anterior."))
    if r.creditos_em_despesa > 0:
        out.append(("atencao", f"{brl(r.creditos_em_despesa)} em créditos estão em categorias de despesa e "
                               "não entram nas entradas (ex.: empréstimo recebido, estorno). "
                               "Se forem receita, troque a categoria em Lançar."))
    if r.sem_categoria:
        n = r.sem_categoria
        out.append(("atencao", f"{n} lançamento{'s' if n > 1 else ''} sem categoria — "
                               "categorize para análises mais precisas."))
    return out
