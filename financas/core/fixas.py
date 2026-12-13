"""Status das despesas fixas de um mês."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .texto import dia_no_mes


@dataclass
class StatusFixa:
    id: int
    nome: str
    valor_previsto: float
    vencimento: date
    status: str          # pago | atrasado | vence_hoje | pendente
    valor_pago: float | None
    data_pagamento: date | None
    dias: int            # dias até o vencimento (negativo = atraso)


ROTULO = {"pago": "Pago", "atrasado": "Atrasado", "vence_hoje": "Vence hoje",
          "pendente": "Pendente"}
ICONE = {"pago": "✅", "atrasado": "🔴", "vence_hoje": "🟠", "pendente": "⚪"}


def status_do_mes(fixas: list[dict], pagamentos: list[dict], competencia: date,
                  hoje: date | None = None) -> list[StatusFixa]:
    """`competencia` = qualquer dia do mês de referência."""
    hoje = hoje or date.today()
    comp = competencia.replace(day=1)
    pagos = {p["despesa_fixa_id"]: p for p in pagamentos if p["competencia"] == comp}
    out = []
    for f in fixas:
        if not f.get("ativa", True):
            continue
        venc = dia_no_mes(comp.year, comp.month, int(f["dia_vencimento"]))
        pg = pagos.get(f["id"])
        dias = (venc - hoje).days
        if pg:
            st = "pago"
        elif dias < 0:
            st = "atrasado"
        elif dias == 0:
            st = "vence_hoje"
        else:
            st = "pendente"
        out.append(StatusFixa(
            f["id"], f["nome"], float(f["valor_previsto"]), venc, st,
            float(pg["valor_pago"]) if pg else None,
            pg["data_pagamento"] if pg else None, dias,
        ))
    ordem = {"atrasado": 0, "vence_hoje": 1, "pendente": 2, "pago": 3}
    return sorted(out, key=lambda s: (ordem[s.status], s.vencimento))
