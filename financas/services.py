"""Operações de alto nível usadas pela interface."""
from __future__ import annotations

from datetime import date

import pandas as pd

from .core import categorizador as cz
from .core import importador as im


def carregar_regras(repo) -> list[cz.Regra]:
    return cz.ordenar([cz.Regra(r["padrao"], r["categoria_id"], r["prioridade"])
                       for r in repo.listar("regras_categorizacao")])


def previa_importacao(repo, df_padronizado: pd.DataFrame, conta_id: int) -> pd.DataFrame:
    """Adiciona categoria sugerida, hash e flag de duplicada."""
    regras = carregar_regras(repo)
    existentes = {t["hash"] for t in repo.listar("transacoes") if t.get("hash")}
    out = df_padronizado.copy()
    out["categoria_id"] = out["descricao"].map(lambda d: cz.categorizar(d, regras))
    out["hash"] = im.gerar_hashes(out, conta_id)
    out["duplicada"] = out["hash"].isin(existentes)
    return out


def confirmar_importacao(repo, previa: pd.DataFrame, conta_id: int, arquivo: str,
                         formato: str) -> tuple[int, int]:
    """Grava as linhas não duplicadas. Retorna (novas, ignoradas)."""
    novas = previa[~previa["duplicada"]]
    imp = repo.inserir("importacoes", {"arquivo": arquivo, "formato": formato,
                                       "conta_id": conta_id, "qtd_linhas": len(previa),
                                       "qtd_novas": len(novas)})[0]
    linhas = []
    for _, t in novas.iterrows():
        cat = t["categoria_id"]
        linhas.append({
            "data": t["data"].isoformat(), "descricao": t["descricao"], "valor": float(t["valor"]),
            "conta_id": conta_id, "categoria_id": None if pd.isna(cat) else int(cat),
            "origem": "importacao", "importacao_id": imp["id"], "hash": t["hash"],
        })
    inseridas = repo.inserir_ignorando_duplicadas("transacoes", linhas, "hash") if linhas else 0
    return inseridas, len(previa) - inseridas


def recategorizar_sem_categoria(repo) -> int:
    regras = carregar_regras(repo)
    n = 0
    for t in repo.listar("transacoes"):
        if t["categoria_id"] is None:
            c = cz.categorizar(t["descricao"], regras)
            if c:
                repo.atualizar("transacoes", t["id"], {"categoria_id": c})
                n += 1
    return n


def saldo_guardado(aportes: list[dict], meta_id: int) -> float:
    return round(sum(float(a["valor"]) for a in aportes if a["meta_id"] == meta_id), 2)


def pagos_da_divida(pagamentos: list[dict], divida_id: int) -> dict[int, float]:
    return {p["numero_parcela"]: float(p["valor"]) for p in pagamentos
            if p["divida_id"] == divida_id}


def nomes_categorias(categorias: list[dict]) -> dict[int, str]:
    por_id = {c["id"]: c for c in categorias}
    out = {}
    for c in categorias:
        pai = por_id.get(c.get("pai_id"))
        out[c["id"]] = f"{pai['nome']} › {c['nome']}" if pai else c["nome"]
    return out


def para_data(v) -> date:
    return v if isinstance(v, date) else date.fromisoformat(str(v)[:10])
