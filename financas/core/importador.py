"""Importação de extratos CSV.

Fluxo:
1. `ler_csv(bytes)` descobre codificação, separador e a linha de cabeçalho
   (alguns bancos, como o Inter, colocam linhas de resumo antes da tabela).
2. `detectar_mapeamento(df)` descobre quais colunas são data, descrição e
   valor (ou crédito/débito separados) e se o sinal precisa ser invertido
   (faturas de cartão trazem compras como valores positivos).
3. `converter(df, mapeamento)` devolve um DataFrame padronizado:
   data | descricao | valor | id_externo
4. `gerar_hashes(...)` cria a chave que impede importar a mesma linha duas vezes.

Quando a detecção automática não acerta, a tela de importação permite
escolher as colunas manualmente (o mapeamento é o mesmo objeto).
"""
from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass, field

import pandas as pd

from .texto import normalizar, parse_data, parse_valor

CHAVES_DATA = ("data lancamento", "data", "date", "dt", "data movimento", "data da transacao")
CHAVES_DESC = ("descricao", "historico", "lancamento", "title", "estabelecimento",
               "detalhes", "transacao", "memo", "nome")
CHAVES_VALOR = ("valor", "amount", "valor (r$)", "quantia", "montante")
CHAVES_CREDITO = ("credito", "entrada", "creditos")
CHAVES_DEBITO = ("debito", "saida", "debitos")
CHAVES_ID = ("identificador", "id", "id transacao", "documento")

# Linhas que não são transações (saldo informativo).
IGNORAR_DESCRICOES = ("saldo anterior", "saldo do dia", "saldo final", "saldo total",
                      "saldo disponivel", "s a l d o", "saldo em conta")


@dataclass
class Mapeamento:
    data: str | None = None
    descricao: list[str] = field(default_factory=list)
    valor: str | None = None
    credito: str | None = None
    debito: str | None = None
    id_externo: str | None = None
    inverter_sinal: bool = False
    formato: str = "genérico"

    @property
    def valido(self) -> bool:
        return bool(self.data and self.descricao and (self.valor or self.credito or self.debito))


# ------------------------------------------------------------------ leitura
def _decodificar(conteudo: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return conteudo.decode(enc)
        except UnicodeDecodeError:
            continue
    return conteudo.decode("latin-1", errors="replace")


def _separador(texto: str) -> str:
    """Escolhe o delimitador que aparece em quantidade constante na maioria das linhas.

    Empate (ex.: vírgula decimal em arquivo com ';') favorece ';' e tab sobre ','.
    """
    linhas = [l for l in texto.splitlines()[:60] if l.strip()]
    melhor, melhor_pontos = ",", (-1, -1)
    for prioridade, s in zip((3, 2, 1, 0), (";", "\t", "|", ",")):
        contagens = [l.count(s) for l in linhas if s in l]
        if not contagens:
            continue
        moda = max(set(contagens), key=contagens.count)
        pontos = (contagens.count(moda) * (1 if moda > 0 else 0), prioridade)
        if pontos > melhor_pontos:
            melhor, melhor_pontos = s, pontos
    return melhor


def _parece_cabecalho(celulas: list[str]) -> bool:
    norm = [normalizar(c) for c in celulas]
    tem_data = any(n in CHAVES_DATA or n.startswith("data") for n in norm)
    tem_valor = any(n in CHAVES_VALOR or n.startswith("valor") or n in CHAVES_CREDITO
                    or n in CHAVES_DEBITO for n in norm)
    return tem_data and tem_valor


def ler_csv(conteudo: bytes) -> pd.DataFrame:
    """Lê o CSV como texto (todas as colunas str), já a partir do cabeçalho real."""
    texto = _decodificar(conteudo)
    sep = _separador(texto)
    linhas = list(csv.reader(io.StringIO(texto), delimiter=sep))
    linhas = [l for l in linhas if any(c.strip() for c in l)]
    if not linhas:
        raise ValueError("Arquivo vazio.")

    idx_cab = next((i for i, l in enumerate(linhas[:60]) if _parece_cabecalho(l)), None)
    if idx_cab is None:
        # Sem cabeçalho (ex.: alguns extratos do Itaú): nomeia colunas genéricas.
        largura = max(len(l) for l in linhas)
        cab = [f"coluna_{i + 1}" for i in range(largura)]
        corpo = linhas
    else:
        cab = [c.strip() or f"coluna_{i + 1}" for i, c in enumerate(linhas[idx_cab])]
        corpo = linhas[idx_cab + 1 :]
        largura = len(cab)

    corpo = [(l + [""] * largura)[:largura] for l in corpo]
    # Garante nomes únicos
    vistos: dict[str, int] = {}
    nomes = []
    for c in cab:
        n = vistos.get(c, 0)
        nomes.append(c if n == 0 else f"{c}_{n + 1}")
        vistos[c] = n + 1
    df = pd.DataFrame(corpo, columns=nomes, dtype=str)
    return df.apply(lambda col: col.str.strip())


# ------------------------------------------------------------------ detecção
def _coluna_por_nome(colunas: list[str], chaves: tuple[str, ...]) -> str | None:
    norm = {c: normalizar(c) for c in colunas}
    for chave in chaves:
        for c, n in norm.items():
            if n == chave:
                return c
    for chave in chaves:
        for c, n in norm.items():
            if n.startswith(chave):
                return c
    return None


def _taxa(serie: pd.Series, func) -> float:
    s = serie.dropna()
    s = s[s.astype(str).str.strip() != ""]
    if s.empty:
        return 0.0
    return s.map(lambda x: func(x) is not None).mean()


def _detectar_por_conteudo(df: pd.DataFrame) -> Mapeamento:
    m = Mapeamento(formato="sem cabeçalho")
    amostra = df.head(50)
    datas = [c for c in df.columns if _taxa(amostra[c], parse_data) > 0.8]
    valores = [c for c in df.columns if c not in datas and _taxa(amostra[c], parse_valor) > 0.8]
    textos = [c for c in df.columns if c not in datas and c not in valores]
    m.data = datas[0] if datas else None
    # Em extratos com saldo, a primeira coluna numérica costuma ser o valor.
    m.valor = valores[0] if valores else None
    if textos:
        m.descricao = [max(textos, key=lambda c: amostra[c].str.len().mean())]
    return m


def detectar_mapeamento(df: pd.DataFrame) -> Mapeamento:
    cols = list(df.columns)
    norm = {normalizar(c) for c in cols}

    # Nubank — fatura do cartão: date,title,amount (compras positivas)
    if {"date", "title", "amount"} <= norm:
        return Mapeamento(
            data=_coluna_por_nome(cols, ("date",)),
            descricao=[_coluna_por_nome(cols, ("title",))],
            valor=_coluna_por_nome(cols, ("amount",)),
            inverter_sinal=True, formato="Nubank — fatura do cartão",
        )
    # Nubank — conta: Data,Valor,Identificador,Descrição
    if {"data", "valor", "identificador", "descricao"} <= norm:
        return Mapeamento(
            data=_coluna_por_nome(cols, ("data",)),
            descricao=[_coluna_por_nome(cols, ("descricao",))],
            valor=_coluna_por_nome(cols, ("valor",)),
            id_externo=_coluna_por_nome(cols, ("identificador",)),
            formato="Nubank — conta",
        )
    # Inter: Data Lançamento;Histórico;Descrição;Valor;Saldo
    if "data lancamento" in norm and "historico" in norm:
        desc = [c for c in (_coluna_por_nome(cols, ("historico",)),
                            _coluna_por_nome(cols, ("descricao",))) if c]
        return Mapeamento(
            data=_coluna_por_nome(cols, ("data lancamento",)),
            descricao=desc,
            valor=_coluna_por_nome(cols, ("valor",)),
            formato="Inter — conta",
        )

    if all(c.startswith("coluna_") for c in cols):
        return _detectar_por_conteudo(df)

    m = Mapeamento()
    m.data = _coluna_por_nome(cols, CHAVES_DATA)
    desc = _coluna_por_nome(cols, CHAVES_DESC)
    m.descricao = [desc] if desc else []
    m.valor = _coluna_por_nome([c for c in cols if normalizar(c) != "saldo"], CHAVES_VALOR)
    if not m.valor:
        m.credito = _coluna_por_nome(cols, CHAVES_CREDITO)
        m.debito = _coluna_por_nome(cols, CHAVES_DEBITO)
    m.id_externo = _coluna_por_nome(cols, CHAVES_ID)
    if not m.valido:
        por_conteudo = _detectar_por_conteudo(df)
        m.data = m.data or por_conteudo.data
        m.descricao = m.descricao or por_conteudo.descricao
        if not (m.valor or m.credito or m.debito):
            m.valor = por_conteudo.valor
    return m


# ------------------------------------------------------------------ conversão
def converter(df: pd.DataFrame, m: Mapeamento) -> tuple[pd.DataFrame, int]:
    """Retorna (transações padronizadas, quantidade de linhas descartadas)."""
    if not m.valido:
        raise ValueError("Mapeamento incompleto: informe data, descrição e valor.")
    saida = []
    descartadas = 0
    for _, linha in df.iterrows():
        d = parse_data(linha.get(m.data))
        desc = " - ".join(
            str(linha.get(c, "")).strip() for c in m.descricao
            if str(linha.get(c, "")).strip()
        )
        if m.valor:
            v = parse_valor(linha.get(m.valor))
        else:
            cred = parse_valor(linha.get(m.credito)) if m.credito else None
            deb = parse_valor(linha.get(m.debito)) if m.debito else None
            if cred is None and deb is None:
                v = None
            else:
                v = abs(cred or 0) - abs(deb or 0)
        if d is None or v is None or v == 0 or not desc:
            descartadas += 1
            continue
        if any(normalizar(desc).startswith(p) for p in IGNORAR_DESCRICOES):
            descartadas += 1
            continue
        if m.inverter_sinal:
            v = -v
        saida.append({
            "data": d,
            "descricao": desc,
            "valor": round(v, 2),
            "id_externo": str(linha.get(m.id_externo, "")).strip() if m.id_externo else "",
        })
    out = pd.DataFrame(saida, columns=["data", "descricao", "valor", "id_externo"])
    return out, descartadas


def gerar_hashes(transacoes: pd.DataFrame, conta_id: int) -> list[str]:
    """Chave de deduplicação estável.

    Usa o identificador do banco quando existe. Sem ele, combina conta, data,
    valor e descrição + o número da ocorrência (duas compras iguais no mesmo
    dia continuam sendo duas transações).
    """
    hashes = []
    ocorrencias: dict[str, int] = {}
    for _, t in transacoes.iterrows():
        if t.get("id_externo"):
            base = f"{conta_id}|id|{t['id_externo']}"
        else:
            base = f"{conta_id}|{t['data']}|{t['valor']:.2f}|{normalizar(t['descricao'])}"
            n = ocorrencias.get(base, 0)
            ocorrencias[base] = n + 1
            base = f"{base}|{n}"
        hashes.append(hashlib.sha1(base.encode()).hexdigest())
    return hashes
