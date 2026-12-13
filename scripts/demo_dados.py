"""Popula o banco LOCAL (data/local.db) com dados fictícios para testar o app.
Uso: python scripts/demo_dados.py
"""
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from financas.core import padroes  # noqa: E402
from financas.data.repository import SQLiteRepo  # noqa: E402
from financas.services import carregar_regras  # noqa: E402
from financas.core.categorizador import categorizar  # noqa: E402

random.seed(7)
Path("data/local.db").unlink(missing_ok=True)
repo = SQLiteRepo("data/local.db")
padroes.semear(repo)
c_corr = repo.inserir("contas", {"nome": "Nubank conta", "tipo": "corrente"})[0]["id"]
c_cart = repo.inserir("contas", {"nome": "Nubank cartão", "tipo": "cartao"})[0]["id"]
c_vr = repo.inserir("contas", {"nome": "Vale refeição", "tipo": "vr"})[0]["id"]
cats = {c["nome"]: c["id"] for c in repo.listar("categorias")}
regras = carregar_regras(repo)

hoje = date.today()
gastos = [("SUPERMERCADO ASSAI", 180, 420), ("IFOOD *RESTAURANTE", 30, 90), ("UBER *TRIP", 15, 45),
          ("POSTO SHELL", 120, 250), ("DROGASIL", 30, 120), ("PADARIA CENTRAL", 8, 30),
          ("AMAZON MARKETPLACE", 40, 300), ("RESTAURANTE SABOR", 50, 140)]
linhas = []
for m in range(5, -1, -1):
    ini = (hoje.replace(day=1) - timedelta(days=30 * m)).replace(day=1)
    linhas.append((ini, "SALARIO MWM", 6200.0, c_corr))
    linhas.append((ini + timedelta(days=4), "ALUGUEL IMOBILIARIA", -1500.0, c_corr))
    linhas.append((ini + timedelta(days=9), "CPFL ENERGIA", -random.uniform(150, 260), c_corr))
    linhas.append((ini + timedelta(days=11), "NETFLIX", -55.9, c_cart))
    for _ in range(random.randint(14, 20)):
        nome, a, b = random.choice(gastos)
        linhas.append((ini + timedelta(days=random.randint(0, 27)), nome, -random.uniform(a, b), c_cart))
for dt, desc, v, conta in linhas:
    if dt > hoje:
        continue
    cat = categorizar(desc, regras)
    repo.inserir("transacoes", {"data": dt.isoformat(), "descricao": desc, "valor": round(v, 2),
                                "conta_id": conta, "categoria_id": cat, "origem": "manual"})
repo.inserir("transacoes", {"data": hoje.isoformat(), "descricao": "COMPRA SEM REGRA XYZ", "valor": -88.0,
                            "conta_id": c_cart, "categoria_id": None, "origem": "manual"})

meta = repo.inserir("metas", {"nome": "Viajar em 2028", "valor_alvo": 30000, "prazo": "2028-07-01"})[0]
repo.inserir("aportes_meta", {"meta_id": meta["id"], "valor": 1000, "data": hoje.isoformat()})
m2 = repo.inserir("metas", {"nome": "Reserva de emergência", "valor_alvo": 20000, "prazo": "2027-06-30"})[0]
repo.inserir("aportes_meta", {"meta_id": m2["id"], "valor": 6500, "data": hoje.isoformat()})
dv = repo.inserir("dividas", {"nome": "Empréstimo pessoal", "credor": "Banco X", "valor_contratado": 8000,
                              "parcelas": 12, "taxa_mensal": 1.99, "sistema": "price",
                              "data_primeira_parcela": (hoje - timedelta(days=95)).isoformat()})[0]
for n in (1, 2):
    repo.inserir("pagamentos_divida", {"divida_id": dv["id"], "numero_parcela": n, "valor": 756.5})
for nome, v, dia in (("Aluguel", 1500, 5), ("Energia", 200, 9), ("Internet", 119.9, 15), ("Faculdade", 389, 20)):
    repo.inserir("despesas_fixas", {"nome": nome, "valor_previsto": v, "dia_vencimento": dia})
print("Dados de demonstração criados em data/local.db")
