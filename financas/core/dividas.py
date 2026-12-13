"""Contratos de dívida: cronograma (Price/SAC), saldo devedor e simulações."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from .texto import somar_meses


@dataclass
class Parcela:
    numero: int
    vencimento: date
    valor: float
    juros: float
    amortizacao: float
    saldo: float  # saldo devedor após pagar esta parcela


def parcela_price(pv: float, taxa: float, n: int) -> float:
    """taxa em decimal ao mês (1,99% → 0.0199)."""
    if n <= 0:
        return 0.0
    if taxa == 0:
        return pv / n
    return pv * taxa / (1 - (1 + taxa) ** -n)


def cronograma(pv: float, n: int, taxa_pct: float, sistema: str,
               primeira: date) -> list[Parcela]:
    taxa = taxa_pct / 100
    saldo = pv
    parcelas: list[Parcela] = []
    pmt = parcela_price(pv, taxa, n)
    amort_sac = pv / n
    for k in range(1, n + 1):
        juros = saldo * taxa
        if sistema == "sac":
            amort = amort_sac
            valor = amort + juros
        else:
            valor = pmt
            amort = valor - juros
        if k == n:  # absorve arredondamentos
            amort = saldo
            valor = amort + juros
        saldo = max(saldo - amort, 0.0)
        parcelas.append(Parcela(k, somar_meses(primeira, k - 1), round(valor, 2),
                                round(juros, 2), round(amort, 2), round(saldo, 2)))
    return parcelas


@dataclass
class ResumoDivida:
    parcelas_total: int
    parcelas_pagas: int
    valor_pago: float
    saldo_devedor: float
    proxima: Parcela | None
    atrasadas: list[Parcela]
    juros_restantes: float
    total_restante: float
    quitacao_prevista: date | None
    parcela_atual: float


def resumir_divida(crono: list[Parcela], pagos: dict[int, float],
                   hoje: date | None = None) -> ResumoDivida:
    """`pagos` = {numero_parcela: valor_pago}."""
    hoje = hoje or date.today()
    abertas = [p for p in crono if p.numero not in pagos]
    pagas = [p for p in crono if p.numero in pagos]
    # Saldo devedor = soma das amortizações ainda não pagas.
    saldo = round(sum(p.amortizacao for p in abertas), 2)
    proxima = abertas[0] if abertas else None
    return ResumoDivida(
        parcelas_total=len(crono),
        parcelas_pagas=len(pagas),
        valor_pago=round(sum(pagos.values()), 2),
        saldo_devedor=saldo,
        proxima=proxima,
        atrasadas=[p for p in abertas if p.vencimento < hoje],
        juros_restantes=round(sum(p.juros for p in abertas), 2),
        total_restante=round(sum(p.valor for p in abertas), 2),
        quitacao_prevista=abertas[-1].vencimento if abertas else None,
        parcela_atual=proxima.valor if proxima else 0.0,
    )


@dataclass
class Simulacao:
    modo: str
    parcelas_antes: int
    parcelas_depois: int
    parcela_antes: float
    parcela_depois: float
    juros_antes: float
    juros_depois: float

    @property
    def economia_juros(self) -> float:
        return round(self.juros_antes - self.juros_depois, 2)

    @property
    def meses_a_menos(self) -> int:
        return self.parcelas_antes - self.parcelas_depois


def simular_amortizacao(saldo: float, n_restantes: int, taxa_pct: float, sistema: str,
                        extra: float, modo: str = "prazo") -> Simulacao:
    """Amortização extraordinária hoje.

    modo "prazo": mantém a parcela e reduz o número de parcelas.
    modo "parcela": mantém o prazo e reduz o valor da parcela.
    """
    taxa = taxa_pct / 100
    hoje = date.today()
    antes = cronograma(saldo, n_restantes, taxa_pct, sistema, hoje)
    juros_antes = sum(p.juros for p in antes)
    novo_saldo = max(saldo - extra, 0.0)
    if novo_saldo <= 0:
        return Simulacao(modo, n_restantes, 0, antes[0].valor, 0.0, round(juros_antes, 2), 0.0)

    if modo == "parcela":
        depois = cronograma(novo_saldo, n_restantes, taxa_pct, sistema, hoje)
        n_depois = n_restantes
    else:
        if sistema == "sac":
            amort = saldo / n_restantes
            n_depois = math.ceil(round(novo_saldo / amort, 6))
        else:
            pmt = parcela_price(saldo, taxa, n_restantes)
            if taxa == 0:
                n_depois = math.ceil(round(novo_saldo / pmt, 6))
            else:
                n_depois = math.ceil(round(-math.log(1 - taxa * novo_saldo / pmt)
                                           / math.log(1 + taxa), 6))
        n_depois = max(n_depois, 1)
        depois = _cronograma_parcela_fixa(novo_saldo, taxa, sistema, antes, n_depois)
    return Simulacao(modo, n_restantes, n_depois, antes[0].valor, depois[0].valor,
                     round(juros_antes, 2), round(sum(p.juros for p in depois), 2))


def _cronograma_parcela_fixa(saldo: float, taxa: float, sistema: str,
                             original: list[Parcela], n: int) -> list[Parcela]:
    """Mantém a parcela (Price) ou a amortização (SAC) originais com saldo menor."""
    parcelas = []
    amort_sac = original[0].amortizacao
    pmt = original[0].valor
    for k in range(1, n + 1):
        juros = saldo * taxa
        amort = amort_sac if sistema == "sac" else pmt - juros
        if k == n or amort >= saldo:
            amort = saldo
        valor = amort + juros
        saldo = max(saldo - amort, 0.0)
        parcelas.append(Parcela(k, original[0].vencimento, round(valor, 2), round(juros, 2),
                                round(amort, 2), round(saldo, 2)))
        if saldo <= 0:
            break
    return parcelas
