import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from financas import services as sv  # noqa: E402
from financas.core import categorizador as cz  # noqa: E402
from financas.core import dividas as dv  # noqa: E402
from financas.core import fixas as fx  # noqa: E402
from financas.core import importador as im  # noqa: E402
from financas.core import insights as ins  # noqa: E402
from financas.core import metas as mt  # noqa: E402
from financas.core import padroes  # noqa: E402
from financas.core.texto import brl, parse_data, parse_valor, somar_meses  # noqa: E402
from financas.data.repository import SQLiteRepo  # noqa: E402

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


@pytest.mark.parametrize("bruto,esperado", [
    ("1.234,56", 1234.56), ("-1234.56", -1234.56), ("R$ 1.234,56", 1234.56),
    ("(12,00)", -12.0), ("12,00 D", -12.0), ("1,234.56", 1234.56), ("-45,90", -45.9),
    ("", None), ("abc", None),
])
def test_parse_valor(bruto, esperado):
    assert parse_valor(bruto) == esperado


def test_datas_e_formatos():
    assert parse_data("03/12/2026") == date(2026, 12, 3)
    assert parse_data("2026-12-03") == date(2026, 12, 3)
    assert somar_meses(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert brl(-1234.5) == "-R$ 1.234,50"


@pytest.mark.parametrize("arquivo,formato,n,primeiro", [
    ("nubank_conta.csv", "Nubank — conta", 5, 5200.0),
    ("inter.csv", "Inter — conta", 2, -12.5),
    ("fatura_nubank.csv", "Nubank — fatura do cartão", 2, -23.4),
])
def test_importador_formatos(arquivo, formato, n, primeiro):
    df = im.ler_csv((SAMPLES / arquivo).read_bytes())
    m = im.detectar_mapeamento(df)
    out, _ = im.converter(df, m)
    assert m.formato == formato and len(out) == n and out.iloc[0]["valor"] == primeiro


def test_credito_debito_separados_e_sem_cabecalho():
    csv_ = "Data;Histórico;Crédito;Débito\n01/12/2026;PIX;100,00;\n02/12/2026;MERCADO;;40,00\n"
    df = im.ler_csv(csv_.encode("cp1252"))
    out, _ = im.converter(df, im.detectar_mapeamento(df))
    assert list(out["valor"]) == [100.0, -40.0]
    sem = "01/12/2026;COMPRA X;-10,00;990,00\n02/12/2026;COMPRA Y;-5,00;985,00\n"
    df = im.ler_csv(sem.encode())
    m = im.detectar_mapeamento(df)
    out, _ = im.converter(df, m)
    assert list(out["valor"]) == [-10.0, -5.0]


def test_saldo_ignorado():
    csv_ = "Data;Descrição;Valor\n01/12/2026;SALDO ANTERIOR;100,00\n02/12/2026;PADARIA;-5,00\n"
    out, desc = im.converter(*[im.ler_csv(csv_.encode())] * 1, im.Mapeamento(
        data="Data", descricao=["Descrição"], valor="Valor"))
    assert len(out) == 1 and desc == 1


def test_categorizador_especifico_vence():
    regras = cz.ordenar([cz.Regra("uber", 1), cz.Regra("uber eats", 2), cz.Regra("tim", 3)])
    assert cz.categorizar("UBER *EATS BR", regras) == 2
    assert cz.categorizar("Uber Trip", regras) == 1
    assert cz.categorizar("Pix Timoteo Silva", regras) is None  # "tim" só como palavra inteira


def test_importacao_nao_duplica():
    repo = SQLiteRepo()
    padroes.semear(repo)
    conta = repo.inserir("contas", {"nome": "X", "tipo": "corrente"})[0]["id"]
    df = im.ler_csv((SAMPLES / "nubank_conta.csv").read_bytes())
    out, _ = im.converter(df, im.detectar_mapeamento(df))
    p1 = sv.previa_importacao(repo, out, conta)
    assert sv.confirmar_importacao(repo, p1, conta, "a.csv", "x") == (5, 0)
    p2 = sv.previa_importacao(repo, out, conta)
    assert p2["duplicada"].all()
    assert sv.confirmar_importacao(repo, p2, conta, "a.csv", "x")[0] == 0
    assert len(repo.listar("transacoes")) == 5


def test_duas_compras_iguais_no_mesmo_dia_sao_duas():
    out = pd.DataFrame([{"data": date(2026, 12, 1), "descricao": "CAFE", "valor": -5.0, "id_externo": ""}] * 2)
    h = im.gerar_hashes(out, 1)
    assert h[0] != h[1]


def test_meta_exemplo_do_usuario():
    # Viajar em 2028: alvo 30.000, guardado 1.000
    r = mt.resumir_meta(30000, 1000, date(2028, 12, 31), date(2026, 12, 11), hoje=date(2026, 12, 11))
    assert r.faltante == 29000 and r.meses_restantes == 24
    assert r.mensal_necessario == pytest.approx(29000 / 24)
    assert mt.resumir_meta(100, 100, date(2027, 1, 1), date(2026, 1, 1)).status == "concluida"
    assert mt.resumir_meta(100, 10, date(2020, 1, 1), date(2019, 1, 1)).status == "vencida"


def test_price_fecha_no_zero_e_sac():
    c = dv.cronograma(10000, 12, 2.0, "price", date(2026, 1, 10))
    assert c[0].valor == pytest.approx(945.60, abs=0.02)
    assert c[-1].saldo == 0 and sum(p.amortizacao for p in c) == pytest.approx(10000, abs=0.1)
    s = dv.cronograma(12000, 12, 1.0, "sac", date(2026, 1, 10))
    assert s[0].amortizacao == s[5].amortizacao == 1000 and s[0].valor > s[-1].valor
    assert dv.cronograma(1200, 12, 0, "price", date(2026, 1, 1))[0].valor == 100


def test_resumo_divida_e_atraso():
    c = dv.cronograma(1200, 12, 0, "price", date(2026, 1, 10))
    r = dv.resumir_divida(c, {1: 100.0, 2: 100.0}, hoje=date(2026, 6, 1))
    assert r.parcelas_pagas == 2 and r.saldo_devedor == 1000 and len(r.atrasadas) == 3
    assert r.proxima.numero == 3 and r.quitacao_prevista == date(2026, 12, 10)


def test_amortizacao_extra_economiza():
    s = dv.simular_amortizacao(10000, 12, 2.0, "price", 3000, "prazo")
    assert s.parcelas_depois < 12 and s.economia_juros > 0
    p = dv.simular_amortizacao(10000, 12, 2.0, "price", 3000, "parcela")
    assert p.parcela_depois < p.parcela_antes and p.economia_juros > 0
    assert dv.simular_amortizacao(1000, 6, 2.0, "price", 5000).parcelas_depois == 0


def test_fixas_status():
    fixas = [{"id": 1, "nome": "Aluguel", "valor_previsto": 1500, "dia_vencimento": 5, "ativa": True},
             {"id": 2, "nome": "Luz", "valor_previsto": 200, "dia_vencimento": 15, "ativa": True},
             {"id": 3, "nome": "Net", "valor_previsto": 100, "dia_vencimento": 10, "ativa": True},
             {"id": 4, "nome": "Gás", "valor_previsto": 50, "dia_vencimento": 31, "ativa": True}]
    pag = [{"despesa_fixa_id": 1, "competencia": date(2026, 12, 1), "valor_pago": 1500,
            "data_pagamento": date(2026, 12, 4)}]
    s = {x.nome: x.status for x in fx.status_do_mes(fixas, pag, date(2026, 12, 1), hoje=date(2026, 12, 10))}
    assert s == {"Aluguel": "pago", "Luz": "pendente", "Net": "vence_hoje", "Gás": "pendente"}
    s2 = {x.nome: x.status for x in fx.status_do_mes(fixas, [], date(2026, 12, 1), hoje=date(2026, 12, 11))}
    assert s2["Aluguel"] == "atrasado" and s2["Net"] == "atrasado"


def test_insights_ignoram_transferencias():
    repo = SQLiteRepo()
    padroes.semear(repo)
    conta = repo.inserir("contas", {"nome": "C", "tipo": "corrente"})[0]["id"]
    cats = {c["nome"]: c["id"] for c in repo.listar("categorias")}
    for desc, v, cat in [("Salario", 5000, "Salário"), ("Mercado", -1000, "Mercado"),
                         ("Pagto fatura", -800, "Pagamento de fatura"), ("Estorno", 100, "Mercado")]:
        repo.inserir("transacoes", {"data": "2026-12-05", "descricao": desc, "valor": v,
                                    "conta_id": conta, "categoria_id": cats[cat]})
    df = ins.montar_df(repo.listar("transacoes"), repo.listar("categorias"), repo.listar("contas"))
    r = ins.resumo(df, date(2026, 12, 1), date(2026, 12, 31))
    assert r.entradas == 5000 and r.saidas == 900  # fatura fora; estorno abate mercado
    assert r.taxa_poupanca == pytest.approx(0.82)
