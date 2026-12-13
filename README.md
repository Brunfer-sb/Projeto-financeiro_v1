# App de Finanças

Importe o extrato (CSV), veja para onde o dinheiro vai, acompanhe metas, dívidas e contas fixas.
Python + Streamlit + Supabase. Uso pessoal, pensado para o celular.

## O que tem na v1
- **Cockpit**: entradas, saídas, resultado, taxa de poupança, insights automáticos, gastos por categoria, evolução mensal, maiores gastos, próxima meta e contas fixas. Filtro por intervalo de datas e por conta.
- **Importar**: CSV de qualquer banco (detecção automática de Nubank conta/fatura e Inter; mapeamento manual de colunas para os demais). Reimportar o mesmo período não duplica.
- **Lançamentos**: edição de categoria, lançamento manual (VR/VA, dinheiro) e regras automáticas.
- **Metas**: valor da meta, prazo, reservas (aportes e retiradas), quanto guardar por mês e se está no ritmo.
- **Dívidas**: contratos Price/SAC, cronograma, saldo devedor, pagamento de parcelas, atraso e simulador de amortização extra.
- **Despesas fixas**: status pago/pendente/atrasado por mês.
- Transferências, pagamento de fatura e reservas ficam fora de entradas/saídas (sem contar em dobro).

## Passo a passo

### 1. Supabase
1. Crie um projeto em supabase.com.
2. Abra **SQL Editor**, cole todo o `supabase/schema.sql` e execute.
3. Em **Project Settings > API**, copie a *Project URL* e a chave **service_role**.

### 2. GitHub (privado)
```bash
git init && git add . && git commit -m "App de finanças"
# crie um repositório PRIVADO no GitHub e depois:
git remote add origin git@github.com:SEU_USUARIO/financas.git
git push -u origin main
```

### 3. Hospedagem (Streamlit Community Cloud, grátis)
1. share.streamlit.io > **New app** > escolha o repositório privado, arquivo `app.py`.
2. Em **Advanced settings > Secrets**, cole o conteúdo de `.streamlit/secrets.toml.example` preenchido.
3. Abra a URL no celular e use **Adicionar à tela inicial**.

### Rodar localmente
```bash
pip install -r requirements.txt
python scripts/demo_dados.py     # opcional: dados fictícios em data/local.db
streamlit run app.py             # sem secrets, usa SQLite local
pytest                           # testes
```

## Segurança
- A chave `service_role` ignora as regras do Supabase: ela fica **só** nos Secrets do servidor, nunca no código.
- As tabelas têm RLS ligado sem políticas, então a chave pública não lê nada.
- `APP_PASSWORD` protege o acesso ao app.
- Seus extratos têm dados sensíveis: não suba CSVs reais ao GitHub (o `.gitignore` já bloqueia `*.csv`).

## Primeiros passos no app
1. **Cadastros**: crie suas contas (Itaú, Inter, PicPay, Nubank, Pan, Santander, VR, VA).
2. **Importar**: escolha a conta e suba o CSV.
3. **Lançamentos**: categorize o que ficou sem categoria; crie regras para não repetir.
4. **Metas**: ex. *Viajar em 2028 · meta R$ 30.000 · guardado R$ 1.000*.
5. **Fixas** e **Dívidas**: cadastre os contratos e vencimentos.

## Estrutura
```
app.py                 telas (Streamlit)
financas/core/         regras de negócio puras e testadas (importador, metas, dívidas, insights)
financas/data/         acesso a dados (Supabase em produção, SQLite local/testes)
supabase/schema.sql    banco
tests/                 pytest
```
