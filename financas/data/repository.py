"""Camada de acesso a dados.

Duas implementações com a mesma interface:
- SupabaseRepo: produção (Postgres no Supabase).
- SQLiteRepo: desenvolvimento local / testes, usando o mesmo schema.sql.

A interface é propositalmente simples (CRUD por tabela): o volume de dados de
uma família cabe com folga em memória, então filtros e agregações são feitos
em pandas na camada de serviços.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Protocol

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "supabase" / "schema.sql"

TABELAS = {
    "contas", "categorias", "importacoes", "transacoes", "regras_categorizacao",
    "metas", "aportes_meta", "dividas", "pagamentos_divida",
    "despesas_fixas", "pagamentos_fixas",
}


class Repo(Protocol):
    nome: str

    def listar(self, tabela: str) -> list[dict]: ...
    def inserir(self, tabela: str, linhas: dict | list[dict]) -> list[dict]: ...
    def inserir_ignorando_duplicadas(self, tabela: str, linhas: list[dict], coluna: str) -> int: ...
    def atualizar(self, tabela: str, id_: int, valores: dict) -> None: ...
    def excluir(self, tabela: str, id_: int) -> None: ...
    def excluir_onde(self, tabela: str, coluna: str, valor: Any) -> None: ...


def _checar(tabela: str) -> None:
    if tabela not in TABELAS:
        raise ValueError(f"Tabela desconhecida: {tabela}")


# ---------------------------------------------------------------- Supabase
class SupabaseRepo:
    nome = "supabase"
    _PAGINA = 1000

    def __init__(self, url: str, chave: str):
        from supabase import create_client

        self.cliente = create_client(url, chave)

    def listar(self, tabela: str) -> list[dict]:
        _checar(tabela)
        linhas: list[dict] = []
        inicio = 0
        while True:
            resp = (
                self.cliente.table(tabela).select("*").order("id")
                .range(inicio, inicio + self._PAGINA - 1).execute()
            )
            linhas.extend(resp.data)
            if len(resp.data) < self._PAGINA:
                return linhas
            inicio += self._PAGINA

    def inserir(self, tabela: str, linhas: dict | list[dict]) -> list[dict]:
        _checar(tabela)
        return self.cliente.table(tabela).insert(linhas).execute().data

    def inserir_ignorando_duplicadas(self, tabela: str, linhas: list[dict], coluna: str) -> int:
        _checar(tabela)
        if not linhas:
            return 0
        inseridas = 0
        for i in range(0, len(linhas), 500):
            lote = linhas[i : i + 500]
            resp = (
                self.cliente.table(tabela)
                .upsert(lote, on_conflict=coluna, ignore_duplicates=True)
                .execute()
            )
            inseridas += len(resp.data or [])
        return inseridas

    def atualizar(self, tabela: str, id_: int, valores: dict) -> None:
        _checar(tabela)
        self.cliente.table(tabela).update(valores).eq("id", id_).execute()

    def excluir(self, tabela: str, id_: int) -> None:
        _checar(tabela)
        self.cliente.table(tabela).delete().eq("id", id_).execute()

    def excluir_onde(self, tabela: str, coluna: str, valor: Any) -> None:
        _checar(tabela)
        self.cliente.table(tabela).delete().eq(coluna, valor).execute()


# ---------------------------------------------------------------- SQLite
def _schema_para_sqlite(sql: str) -> str:
    """Traduz o schema Postgres para SQLite (mantém uma única fonte de verdade)."""
    sql = re.sub(r"--[^\n]*", "", sql)
    sql = sql.replace("bigint generated always as identity primary key",
                      "integer primary key autoincrement")
    sql = re.sub(r"timestamptz not null default now\(\)",
                 "text not null default current_timestamp", sql)
    sql = re.sub(r"numeric\(\d+,\d+\)", "real", sql)
    sql = re.sub(r"alter table \w+\s+enable row level security;", "", sql)
    return sql


class SQLiteRepo:
    nome = "sqlite"

    def __init__(self, caminho: str | Path = ":memory:"):
        if caminho != ":memory:":
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(caminho), check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.execute("pragma foreign_keys = on")
        self.con.executescript(_schema_para_sqlite(SCHEMA_PATH.read_text(encoding="utf-8")))
        self.con.commit()

    @staticmethod
    def _limpar(valores: dict) -> dict:
        return {k: (int(v) if isinstance(v, bool) else v) for k, v in valores.items()}

    def _bool(self, tabela: str, linha: dict) -> dict:
        for col in ("ativa", "concluida"):
            if col in linha and linha[col] is not None:
                linha[col] = bool(linha[col])
        return linha

    def listar(self, tabela: str) -> list[dict]:
        _checar(tabela)
        cur = self.con.execute(f"select * from {tabela} order by id")
        return [self._bool(tabela, dict(r)) for r in cur.fetchall()]

    def _insert_sql(self, tabela: str, colunas: Iterable[str], ou: str = "") -> str:
        cols = list(colunas)
        marcas = ", ".join("?" for _ in cols)
        return f"insert {ou} into {tabela} ({', '.join(cols)}) values ({marcas})"

    def inserir(self, tabela: str, linhas: dict | list[dict]) -> list[dict]:
        _checar(tabela)
        lista = [linhas] if isinstance(linhas, dict) else linhas
        ids = []
        for linha in lista:
            linha = self._limpar(linha)
            cur = self.con.execute(self._insert_sql(tabela, linha.keys()), list(linha.values()))
            ids.append(cur.lastrowid)
        self.con.commit()
        if not ids:
            return []
        marcas = ", ".join("?" for _ in ids)
        cur = self.con.execute(f"select * from {tabela} where id in ({marcas}) order by id", ids)
        return [self._bool(tabela, dict(r)) for r in cur.fetchall()]

    def inserir_ignorando_duplicadas(self, tabela: str, linhas: list[dict], coluna: str) -> int:
        _checar(tabela)
        inseridas = 0
        for linha in linhas:
            linha = self._limpar(linha)
            cur = self.con.execute(self._insert_sql(tabela, linha.keys(), "or ignore"),
                                   list(linha.values()))
            inseridas += cur.rowcount
        self.con.commit()
        return inseridas

    def atualizar(self, tabela: str, id_: int, valores: dict) -> None:
        _checar(tabela)
        valores = self._limpar(valores)
        sets = ", ".join(f"{k} = ?" for k in valores)
        self.con.execute(f"update {tabela} set {sets} where id = ?", [*valores.values(), id_])
        self.con.commit()

    def excluir(self, tabela: str, id_: int) -> None:
        _checar(tabela)
        self.con.execute(f"delete from {tabela} where id = ?", [id_])
        self.con.commit()

    def excluir_onde(self, tabela: str, coluna: str, valor: Any) -> None:
        _checar(tabela)
        if not re.fullmatch(r"\w+", coluna):
            raise ValueError("coluna inválida")
        self.con.execute(f"delete from {tabela} where {coluna} = ?", [valor])
        self.con.commit()
