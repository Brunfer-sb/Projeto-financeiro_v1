"""Categorias e regras iniciais (o usuário pode editar tudo depois)."""

CATEGORIAS_PADRAO: dict[str, dict[str, list[str]]] = {
    "receita": {
        "Salário": ["Salário", "13º salário", "Férias", "PLR"],
        "Benefícios": ["Vale refeição", "Vale alimentação"],
        "Renda extra": ["Freelance", "Vendas", "Reembolsos"],
        "Rendimentos": ["Juros", "Dividendos"],
        "Outras receitas": [],
    },
    "despesa": {
        "Moradia": ["Aluguel", "Condomínio", "Energia", "Água", "Gás", "Internet", "Manutenção"],
        "Alimentação": ["Mercado", "Restaurante", "Delivery", "Padaria"],
        "Transporte": ["Combustível", "App de transporte", "Estacionamento", "Pedágio",
                       "Manutenção do carro", "Transporte público"],
        "Saúde": ["Farmácia", "Plano de saúde", "Consultas"],
        "Educação": ["Faculdade", "Cursos", "Livros"],
        "Lazer": ["Passeios", "Viagens", "Streaming", "Bares"],
        "Compras": ["Roupas", "Eletrônicos", "Casa", "Presentes"],
        "Pets": ["Ração", "Veterinário", "Petshop"],
        "Cuidados pessoais": ["Cabelo", "Academia", "Cosméticos"],
        "Contas e serviços": ["Celular", "Assinaturas", "Tarifas bancárias", "Impostos"],
        "Dívidas": ["Empréstimo", "Financiamento", "Juros e multas"],
        "Outras despesas": [],
    },
    "transferencia": {
        "Transferência entre contas": [],
        "Pagamento de fatura": [],
        "Reserva para metas": [],
        "Investimento": [],
    },
}

# (texto contido na descrição, "Categoria > Subcategoria")
REGRAS_PADRAO: list[tuple[str, str]] = [
    ("ifood", "Alimentação > Delivery"),
    ("rappi", "Alimentação > Delivery"),
    ("ze delivery", "Alimentação > Delivery"),
    ("uber eats", "Alimentação > Delivery"),
    ("uber", "Transporte > App de transporte"),
    ("99 tecnologia", "Transporte > App de transporte"),
    ("99app", "Transporte > App de transporte"),
    ("posto", "Transporte > Combustível"),
    ("shell", "Transporte > Combustível"),
    ("ipiranga", "Transporte > Combustível"),
    ("sem parar", "Transporte > Pedágio"),
    ("conectcar", "Transporte > Pedágio"),
    ("veloe", "Transporte > Pedágio"),
    ("netflix", "Lazer > Streaming"),
    ("spotify", "Lazer > Streaming"),
    ("disney", "Lazer > Streaming"),
    ("prime video", "Lazer > Streaming"),
    ("hbo", "Lazer > Streaming"),
    ("max.com", "Lazer > Streaming"),
    ("youtube", "Lazer > Streaming"),
    ("drogasil", "Saúde > Farmácia"),
    ("droga raia", "Saúde > Farmácia"),
    ("drogaria", "Saúde > Farmácia"),
    ("farmacia", "Saúde > Farmácia"),
    ("pague menos", "Saúde > Farmácia"),
    ("supermercado", "Alimentação > Mercado"),
    ("mercado", "Alimentação > Mercado"),
    ("assai", "Alimentação > Mercado"),
    ("atacadao", "Alimentação > Mercado"),
    ("carrefour", "Alimentação > Mercado"),
    ("padaria", "Alimentação > Padaria"),
    ("restaurante", "Alimentação > Restaurante"),
    ("petz", "Pets > Petshop"),
    ("cobasi", "Pets > Petshop"),
    ("smart fit", "Cuidados pessoais > Academia"),
    ("smartfit", "Cuidados pessoais > Academia"),
    ("aluguel", "Moradia > Aluguel"),
    ("condominio", "Moradia > Condomínio"),
    ("cpfl", "Moradia > Energia"),
    ("enel", "Moradia > Energia"),
    ("sabesp", "Moradia > Água"),
    ("vivo", "Contas e serviços > Celular"),
    ("claro", "Contas e serviços > Celular"),
    ("tim", "Contas e serviços > Celular"),
    ("tarifa", "Contas e serviços > Tarifas bancárias"),
    ("iof", "Contas e serviços > Tarifas bancárias"),
    ("uniasselvi", "Educação > Faculdade"),
    ("salario", "Salário > Salário"),
    ("pagamento de fatura", "Pagamento de fatura"),
    ("pagto fatura", "Pagamento de fatura"),
    ("pagamento recebido", "Pagamento de fatura"),
    ("rendimento", "Rendimentos > Juros"),
    ("amazon", "Compras > Casa"),
    ("mercadolivre", "Compras > Casa"),
    ("mercado livre", "Compras > Casa"),
    ("shopee", "Compras > Casa"),
]


def semear(repo) -> None:
    """Cria categorias e regras padrão se o banco ainda não tem categorias."""
    if repo.listar("categorias"):
        return
    por_caminho: dict[str, int] = {}
    for tipo, cats in CATEGORIAS_PADRAO.items():
        for nome, subs in cats.items():
            pai = repo.inserir("categorias", {"nome": nome, "tipo": tipo})[0]
            por_caminho[nome] = pai["id"]
            if subs:
                filhos = repo.inserir(
                    "categorias", [{"nome": s, "tipo": tipo, "pai_id": pai["id"]} for s in subs]
                )
                for f in filhos:
                    por_caminho[f"{nome} > {f['nome']}"] = f["id"]
    regras = []
    for i, (padrao, caminho) in enumerate(REGRAS_PADRAO):
        if caminho in por_caminho:
            regras.append({"padrao": padrao, "categoria_id": por_caminho[caminho],
                           "prioridade": 100 + i})
    if regras:
        repo.inserir("regras_categorizacao", regras)
