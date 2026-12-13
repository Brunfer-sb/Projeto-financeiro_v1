"""Cálculos de metas e reservas."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .texto import meses_entre


@dataclass
class ResumoMeta:
    alvo: float
    guardado: float
    faltante: float
    progresso: float           # 0..1
    meses_restantes: int
    mensal_necessario: float
    esperado_hoje: float        # quanto deveria estar guardado num ritmo linear
    status: str                 # concluida | vencida | no_ritmo | atrasada
    dias_restantes: int


def resumir_meta(alvo: float, guardado: float, prazo: date, criada_em: date,
                 hoje: date | None = None) -> ResumoMeta:
    hoje = hoje or date.today()
    faltante = max(alvo - guardado, 0.0)
    progresso = min(guardado / alvo, 1.0) if alvo else 0.0
    dias_restantes = (prazo - hoje).days

    # Meses de aporte restantes contando o mês atual: dez/26 → dez/28 = 24.
    meses_restantes = max(meses_entre(hoje, prazo), 0)
    if dias_restantes >= 0:
        meses_restantes = max(meses_restantes, 1)
    mensal = faltante / meses_restantes if meses_restantes else faltante

    total_dias = max((prazo - criada_em).days, 1)
    decorrido = min(max((hoje - criada_em).days, 0), total_dias)
    esperado = alvo * decorrido / total_dias

    if faltante <= 0:
        status = "concluida"
    elif dias_restantes < 0:
        status = "vencida"
    elif guardado + 0.005 >= esperado:
        status = "no_ritmo"
    else:
        status = "atrasada"

    return ResumoMeta(alvo, guardado, faltante, progresso, meses_restantes, mensal,
                      esperado, status, dias_restantes)


ROTULO_STATUS = {
    "concluida": "Concluída",
    "vencida": "Prazo vencido",
    "no_ritmo": "No ritmo",
    "atrasada": "Abaixo do ritmo",
}
