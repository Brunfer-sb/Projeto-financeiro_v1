"""Categorização automática por regras de texto."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .texto import normalizar


def _busca(texto: str) -> str:
    """Normaliza e troca pontuação por espaço: "UBER *EATS" → "uber eats"."""
    return re.sub(r"[^a-z0-9]+", " ", normalizar(texto)).strip()


@dataclass
class Regra:
    padrao: str
    categoria_id: int
    prioridade: int = 100

    def __post_init__(self):
        p = re.escape(_busca(self.padrao))
        # Padrões curtos ("tim", "iof") exigem palavra inteira; os demais, início de palavra.
        sufixo = r"(?!\w)" if len(_busca(self.padrao)) <= 4 else ""
        self._re = re.compile(rf"(?<!\w){p}{sufixo}")

    def casa(self, descricao_normalizada: str) -> bool:
        return bool(self._re.search(descricao_normalizada))


def ordenar(regras: list[Regra]) -> list[Regra]:
    # O padrão mais específico (mais longo) vence: "uber eats" antes de "uber".
    return sorted(regras, key=lambda r: (-len(_busca(r.padrao)), r.prioridade))


def categorizar(descricao: str, regras: list[Regra]) -> int | None:
    """`regras` deve vir de `ordenar()`."""
    d = _busca(descricao)
    for r in regras:
        if r.casa(d):
            return r.categoria_id
    return None


def sugerir_padrao(descricao: str) -> str:
    """Sugere um texto de regra a partir de uma descrição de extrato.

    Remove prefixos comuns de meio de pagamento e números (datas, códigos)
    para chegar ao nome do estabelecimento.
    """
    d = normalizar(descricao)
    d = re.sub(r"^(compra (no )?(cartao|debito|credito)|pix (enviado|recebido)|"
               r"transferencia (enviada|recebida)( pelo pix)?|pagamento( de)?|"
               r"pag\*|pg \*|deb(ito)? aut(omatico)?|ted|doc)\s*[-:]?\s*", "", d)
    d = re.sub(r"[\d/.*:-]+", " ", d)
    palavras = [p for p in d.split() if len(p) > 1][:3]
    return " ".join(palavras)
