-- =====================================================================
-- App de Finanças — schema do Supabase (Postgres)
-- Rode este arquivo inteiro no SQL Editor do Supabase (uma vez).
-- Convenção de valores: transacoes.valor > 0 = entrada, < 0 = saída.
-- =====================================================================

-- ---------- Contas (bancos, cartões, VR, VA, dinheiro) ----------
create table if not exists contas (
    id          bigint generated always as identity primary key,
    nome        text not null unique,
    tipo        text not null check (tipo in ('corrente','cartao','vr','va','poupanca','investimento','dinheiro')),
    banco       text,
    ativa       boolean not null default true,
    criado_em   timestamptz not null default now()
);

-- ---------- Categorias e subcategorias ----------
-- tipo: receita | despesa | transferencia (transferências entre contas próprias
-- não entram em entradas/saídas do cockpit)
create table if not exists categorias (
    id          bigint generated always as identity primary key,
    nome        text not null,
    tipo        text not null check (tipo in ('receita','despesa','transferencia')),
    pai_id      bigint references categorias(id) on delete cascade,
    criado_em   timestamptz not null default now(),
    unique (nome, pai_id)
);

-- ---------- Importações (histórico de arquivos enviados) ----------
create table if not exists importacoes (
    id          bigint generated always as identity primary key,
    arquivo     text not null,
    formato     text,
    conta_id    bigint not null references contas(id),
    qtd_linhas  int not null default 0,
    qtd_novas   int not null default 0,
    criado_em   timestamptz not null default now()
);

-- ---------- Transações ----------
create table if not exists transacoes (
    id            bigint generated always as identity primary key,
    data          date not null,
    descricao     text not null,
    valor         numeric(14,2) not null,
    conta_id      bigint not null references contas(id),
    categoria_id  bigint references categorias(id) on delete set null,
    origem        text not null default 'manual' check (origem in ('manual','importacao')),
    importacao_id bigint references importacoes(id) on delete set null,
    hash          text unique,              -- evita importar a mesma linha duas vezes
    observacao    text,
    criado_em     timestamptz not null default now()
);
create index if not exists idx_transacoes_data on transacoes(data);
create index if not exists idx_transacoes_conta on transacoes(conta_id);
create index if not exists idx_transacoes_categoria on transacoes(categoria_id);

-- ---------- Regras de categorização automática ----------
-- Se a descrição contém "padrao" (sem acento, sem caixa) → aplica a categoria.
create table if not exists regras_categorizacao (
    id            bigint generated always as identity primary key,
    padrao        text not null unique,
    categoria_id  bigint not null references categorias(id) on delete cascade,
    prioridade    int not null default 100,
    criado_em     timestamptz not null default now()
);

-- ---------- Metas e reservas ----------
create table if not exists metas (
    id          bigint generated always as identity primary key,
    nome        text not null,
    valor_alvo  numeric(14,2) not null check (valor_alvo > 0),
    prazo       date not null,
    concluida   boolean not null default false,
    criado_em   timestamptz not null default now()
);

-- Cada reserva (aporte) é uma linha; retirada = valor negativo.
create table if not exists aportes_meta (
    id          bigint generated always as identity primary key,
    meta_id     bigint not null references metas(id) on delete cascade,
    data        date not null default current_date,
    valor       numeric(14,2) not null,
    observacao  text,
    criado_em   timestamptz not null default now()
);

-- ---------- Dívidas (contratos) ----------
create table if not exists dividas (
    id                    bigint generated always as identity primary key,
    nome                  text not null,
    credor                text,
    valor_contratado      numeric(14,2) not null check (valor_contratado > 0),
    parcelas              int not null check (parcelas > 0),
    taxa_mensal           numeric(8,4) not null default 0,   -- em %, ex.: 1.99
    sistema               text not null default 'price' check (sistema in ('price','sac')),
    data_primeira_parcela date not null,
    ativa                 boolean not null default true,
    criado_em             timestamptz not null default now()
);

create table if not exists pagamentos_divida (
    id              bigint generated always as identity primary key,
    divida_id       bigint not null references dividas(id) on delete cascade,
    numero_parcela  int not null,
    data            date not null default current_date,
    valor           numeric(14,2) not null,
    criado_em       timestamptz not null default now(),
    unique (divida_id, numero_parcela)
);

-- ---------- Despesas fixas ----------
create table if not exists despesas_fixas (
    id              bigint generated always as identity primary key,
    nome            text not null,
    valor_previsto  numeric(14,2) not null,
    dia_vencimento  int not null check (dia_vencimento between 1 and 31),
    categoria_id    bigint references categorias(id) on delete set null,
    conta_id        bigint references contas(id) on delete set null,
    ativa           boolean not null default true,
    criado_em       timestamptz not null default now()
);

-- competencia = primeiro dia do mês de referência (ex.: 2026-12-01)
create table if not exists pagamentos_fixas (
    id                bigint generated always as identity primary key,
    despesa_fixa_id   bigint not null references despesas_fixas(id) on delete cascade,
    competencia       date not null,
    data_pagamento    date not null default current_date,
    valor_pago        numeric(14,2) not null,
    criado_em         timestamptz not null default now(),
    unique (despesa_fixa_id, competencia)
);

-- ---------- Segurança ----------
-- RLS ligado e SEM políticas: nada é acessível pela chave pública (anon).
-- O app usa a chave service_role, que fica só nos secrets do servidor.
alter table contas               enable row level security;
alter table categorias           enable row level security;
alter table importacoes          enable row level security;
alter table transacoes           enable row level security;
alter table regras_categorizacao enable row level security;
alter table metas                enable row level security;
alter table aportes_meta         enable row level security;
alter table dividas              enable row level security;
alter table pagamentos_divida    enable row level security;
alter table despesas_fixas       enable row level security;
alter table pagamentos_fixas     enable row level security;
