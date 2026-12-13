"""App de Finanças — Streamlit. Execute com: streamlit run app.py"""
from __future__ import annotations

import hmac
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from financas import services as sv
from financas.core import dividas as dv
from financas.core import fixas as fx
from financas.core import importador as im
from financas.core import insights as ins
from financas.core import metas as mt
from financas.core import padroes
from financas.core.texto import brl, data_br, pct, rotulo_mes

st.set_page_config(page_title="Finanças", page_icon="💳", layout="centered",
                   initial_sidebar_state="collapsed")

# Paleta categórica validada (ordem fixa) + tokens de interface
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
AZUL, LARANJA, VERDE, VERMELHO = "#257de0", "#f47230", "#008a17", "#dc3c3d"
TINTA, TINTA2, GRADE = "#191919", "#666666", "#e7e7e7"

st.markdown("""
<style>
.block-container {padding: 3.2rem 0.9rem 4rem; max-width: 720px;}
h1 {font-size: 1.5rem !important; margin-bottom: .2rem;}
h2, h3 {font-size: 1.1rem !important;}
div[data-testid="stMetric"] {background:#fff; border:1px solid #e7e7e7; border-radius:12px; padding:.7rem .9rem;}
div[data-testid="stMetricValue"] {font-size:1.35rem;}
.card {background:#fff; border:1px solid #e7e7e7; border-radius:12px; padding:.8rem 1rem; margin-bottom:.6rem;}
.card small {color:#666;}
.alerta {border-left:4px solid; padding:.5rem .8rem; background:#fff; border-radius:6px; margin-bottom:.4rem; font-size:.92rem;}
.bar {height:10px; background:#e7e7e7; border-radius:5px; overflow:hidden; margin:.35rem 0;}
.bar > div {height:100%; border-radius:5px;}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ infraestrutura
@st.cache_resource
def obter_repo():
    try:
        url, chave = st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
    except Exception:
        url = chave = None
    if url and chave:
        from financas.data.repository import SupabaseRepo
        repo = SupabaseRepo(url, chave)
    else:
        from financas.data.repository import SQLiteRepo
        repo = SQLiteRepo("data/local.db")
    padroes.semear(repo)
    return repo


def exigir_senha() -> None:
    try:
        senha = st.secrets["APP_PASSWORD"]
    except Exception:
        return
    if st.session_state.get("ok"):
        return
    st.title("💳 Finanças")
    digitada = st.text_input("Senha", type="password")
    if digitada:
        if hmac.compare_digest(digitada, str(senha)):
            st.session_state["ok"] = True
            st.rerun()
        st.error("Senha incorreta.")
    st.stop()


def estilizar(fig: go.Figure, altura: int = 300) -> go.Figure:
    fig.update_layout(height=altura, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="#fff",
                      plot_bgcolor="#fff", font=dict(color=TINTA2, size=12),
                      legend=dict(orientation="h", y=-0.2, x=0))
    fig.update_xaxes(gridcolor=GRADE, linecolor="#c2c2c2")
    fig.update_yaxes(gridcolor=GRADE, linecolor="#c2c2c2")
    return fig


def barra(progresso: float, cor: str) -> str:
    return f'<div class="bar"><div style="width:{min(progresso, 1) * 100:.0f}%;background:{cor}"></div></div>'


def dados():
    r = obter_repo()
    return {k: r.listar(k) for k in ("contas", "categorias", "transacoes", "metas",
                                      "aportes_meta", "dividas", "pagamentos_divida",
                                      "despesas_fixas", "pagamentos_fixas")}


# ------------------------------------------------------------------ páginas
def pg_cockpit():
    d = dados()
    st.title("Cockpit")
    hoje = date.today()
    atalhos = {"Este mês": (hoje.replace(day=1), hoje),
               "Mês passado": ((hoje.replace(day=1) - timedelta(days=1)).replace(day=1),
                               hoje.replace(day=1) - timedelta(days=1)),
               "Últimos 90 dias": (hoje - timedelta(days=89), hoje),
               "Este ano": (date(hoje.year, 1, 1), hoje), "Personalizado": None}
    esc = st.radio("Período", list(atalhos), horizontal=True, label_visibility="collapsed")
    if atalhos[esc]:
        ini, fim = atalhos[esc]
    else:
        c1, c2 = st.columns(2)
        ini = c1.date_input("De", hoje.replace(day=1), format="DD/MM/YYYY")
        fim = c2.date_input("Até", hoje, format="DD/MM/YYYY")
    contas_nomes = [c["nome"] for c in d["contas"]]
    sel = st.multiselect("Contas", contas_nomes, placeholder="Todas as contas")

    df = ins.montar_df(d["transacoes"], d["categorias"], d["contas"])
    if df.empty:
        st.info("Ainda não há lançamentos. Vá em **Importar** e suba o extrato de um banco.")
        return
    atual = ins.filtrar(df, ini, fim, sel)
    pi, pf = ins.periodo_anterior(ini, fim)
    ant = ins.filtrar(df, pi, pf, sel)
    r, ra = ins.resumo(atual, ini, fim), ins.resumo(ant, pi, pf)

    c1, c2 = st.columns(2)
    c1.metric("Entradas", brl(r.entradas), pct(ins.variacao(r.entradas, ra.entradas)) if ra.entradas else None)
    c2.metric("Saídas", brl(r.saidas), pct(ins.variacao(r.saidas, ra.saidas)) if ra.saidas else None,
              delta_color="inverse")
    c3, c4 = st.columns(2)
    c3.metric("Resultado", brl(r.saldo, sinal=True))
    c4.metric("Taxa de poupança", pct(r.taxa_poupanca) if r.taxa_poupanca is not None else "—")
    st.caption(f"{data_br(ini)} a {data_br(fim)} · média de {brl(r.media_diaria)}/dia em gastos")

    st.subheader("Insights")
    cores = {"critico": VERMELHO, "atencao": "#f2a600", "info": AZUL, "bom": VERDE}
    icones = {"critico": "🔴", "atencao": "🟠", "info": "🔵", "bom": "🟢"}
    for nivel, txt in ins.alertas(atual, ant, r):
        st.markdown(f'<div class="alerta" style="border-color:{cores[nivel]}">{icones[nivel]} {txt}</div>',
                    unsafe_allow_html=True)

    st.subheader("Para onde foi o dinheiro")
    cats = ins.por_categoria(atual)
    if not cats.empty:
        topo = cats.head(8)
        outros = cats.iloc[8:]["total"].sum()
        if outros > 0:
            topo = pd.concat([topo, pd.DataFrame([{"categoria": "Outras", "total": outros}])])
        topo = topo.iloc[::-1]
        fig = go.Figure(go.Bar(x=topo["total"], y=topo["categoria"], orientation="h",
                               marker_color=AZUL, text=[brl(v) for v in topo["total"]],
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}: %{text}<extra></extra>"))
        fig.update_xaxes(visible=False)
        st.plotly_chart(estilizar(fig, 60 + 38 * len(topo)), use_container_width=True,
                        config={"displayModeBar": False})
        with st.expander("Ver por subcategoria"):
            sub = ins.por_categoria(atual, "subcategoria").head(15)
            sub["total"] = sub["total"].map(brl)
            st.dataframe(sub, hide_index=True, use_container_width=True)

    st.subheader("Evolução mensal")
    mes = ins.por_mes(ins.filtrar(df, date(2000, 1, 1), fim, sel)).tail(12)
    if len(mes) >= 1:
        fig = go.Figure()
        fig.add_bar(x=[rotulo_mes(m) for m in mes["mes"]], y=mes["entradas"], name="Entradas",
                    marker_color=AZUL, marker_cornerradius=4)
        fig.add_bar(x=[rotulo_mes(m) for m in mes["mes"]], y=mes["saidas"], name="Saídas",
                    marker_color=LARANJA, marker_cornerradius=4)
        fig.update_layout(barmode="group", bargap=0.35)
        st.plotly_chart(estilizar(fig), use_container_width=True, config={"displayModeBar": False})

    st.subheader("Maiores gastos")
    g = atual[(atual["tipo"] == "despesa") & (atual["valor"] < 0)].nsmallest(5, "valor")
    for _, t in g.iterrows():
        st.markdown(f'<div class="card"><b>{brl(-t["valor"])}</b> · {t["descricao"]}<br>'
                    f'<small>{data_br(t["data"].date())} · {t["categoria"]} · {t["conta"]}</small></div>',
                    unsafe_allow_html=True)

    st.subheader("Metas e contas fixas")
    _bloco_metas_fixas(d, hoje)


def _bloco_metas_fixas(d, hoje):
    metas = [m for m in d["metas"] if not m["concluida"]]
    resumos = []
    for m in metas:
        g = sv.saldo_guardado(d["aportes_meta"], m["id"])
        resumos.append((m, mt.resumir_meta(float(m["valor_alvo"]), g, sv.para_data(m["prazo"]),
                                           sv.para_data(m["criado_em"]), hoje)))
    if resumos:
        m, r = sorted(resumos, key=lambda x: x[0]["prazo"])[0]
        st.markdown(f'<div class="card"><b>Próxima meta: {m["nome"]}</b><br>'
                    f'<small>{brl(r.guardado)} de {brl(r.alvo)} · prazo {data_br(sv.para_data(m["prazo"]))}</small>'
                    f'{barra(r.progresso, AZUL)}<small>Guardar {brl(r.mensal_necessario)}/mês · '
                    f'{mt.ROTULO_STATUS[r.status]}</small></div>', unsafe_allow_html=True)
    sts = fx.status_do_mes(d["despesas_fixas"], d["pagamentos_fixas"], hoje, hoje)
    pend = [s for s in sts if s.status != "pago"]
    if sts:
        total = sum(s.valor_previsto for s in pend)
        st.markdown(f'<div class="card"><b>Contas fixas do mês</b><br><small>{len(sts) - len(pend)} de '
                    f'{len(sts)} pagas · faltam {brl(total)}</small></div>', unsafe_allow_html=True)
        for s in pend[:4]:
            st.write(f"{fx.ICONE[s.status]} {s.nome} — {brl(s.valor_previsto)} · {data_br(s.vencimento)}")


def pg_importar():
    repo = obter_repo()
    st.title("Importar extrato")
    contas = repo.listar("contas")
    if not contas:
        st.warning("Cadastre uma conta primeiro (página **Cadastros**).")
        return
    conta = st.selectbox("Conta do extrato", contas, format_func=lambda c: f"{c['nome']} ({c['tipo']})")
    arq = st.file_uploader("Arquivo CSV", type=["csv", "txt"])
    if not arq:
        st.caption("Dica: exporte o extrato em CSV no app/internet banking. "
                   "Reimportar o mesmo período não duplica lançamentos.")
        return
    df = im.ler_csv(arq.getvalue())
    m = im.detectar_mapeamento(df)
    st.caption(f"Formato detectado: **{m.formato}**")
    cols = ["—"] + list(df.columns)

    def idx(c): return cols.index(c) if c in cols else 0
    with st.expander("Ajustar colunas", expanded=not m.valido):
        m.data = st.selectbox("Data", cols, idx(m.data))
        m.descricao = st.multiselect("Descrição", list(df.columns), m.descricao)
        modo = st.radio("Valor em", ["Uma coluna", "Crédito e débito separados"],
                        index=0 if (m.valor or not m.credito) else 1, horizontal=True)
        if modo == "Uma coluna":
            m.valor = st.selectbox("Valor", cols, idx(m.valor)); m.credito = m.debito = None
        else:
            m.credito = st.selectbox("Crédito", cols, idx(m.credito))
            m.debito = st.selectbox("Débito", cols, idx(m.debito)); m.valor = None
        m.inverter_sinal = st.checkbox("Inverter sinais (fatura de cartão: compras vêm positivas)",
                                       m.inverter_sinal)
        for campo in ("data", "valor", "credito", "debito"):
            if getattr(m, campo) == "—":
                setattr(m, campo, None)
    if not m.valido:
        st.error("Não consegui identificar data, descrição e valor. Ajuste as colunas acima.")
        st.dataframe(df.head(10))
        return
    out, descartadas = im.converter(df, m)
    if out.empty:
        st.error("Nenhuma transação válida encontrada com esse mapeamento.")
        return
    previa = sv.previa_importacao(repo, out, conta["id"])
    novas = previa[~previa["duplicada"]]
    c1, c2, c3 = st.columns(3)
    c1.metric("Linhas lidas", len(previa)); c2.metric("Novas", len(novas))
    c3.metric("Já importadas", int(previa["duplicada"].sum()))
    st.caption(f"{int(novas['categoria_id'].notna().sum())} de {len(novas)} novas já categorizadas "
               f"automaticamente · {descartadas} linhas ignoradas (saldo/linhas vazias)")
    nomes = sv.nomes_categorias(repo.listar("categorias"))
    ver = previa.assign(categoria=previa["categoria_id"].map(lambda i: nomes.get(i, "") if pd.notna(i) else ""),
                        valor_fmt=previa["valor"].map(brl))
    st.dataframe(ver[["data", "descricao", "valor_fmt", "categoria", "duplicada"]].rename(
        columns={"valor_fmt": "valor"}), hide_index=True, use_container_width=True, height=300)
    if st.button("Confirmar importação", type="primary", disabled=novas.empty):
        n, ign = sv.confirmar_importacao(repo, previa, conta["id"], arq.name, m.formato)
        st.success(f"{n} lançamentos importados ({ign} ignorados).")
        st.balloons()


def pg_lancamentos():
    repo = obter_repo()
    st.title("Lançamentos")
    d = dados()
    nomes = sv.nomes_categorias(d["categorias"])
    contas = {c["id"]: c["nome"] for c in d["contas"]}
    with st.expander("➕ Novo lançamento manual (VR/VA, dinheiro…)"):
        with st.form("novo_lanc", clear_on_submit=True):
            tipo = st.radio("Tipo", ["Despesa", "Receita"], horizontal=True)
            desc = st.text_input("Descrição")
            val = st.number_input("Valor (R$)", min_value=0.01, step=10.0, format="%.2f")
            dt = st.date_input("Data", date.today(), format="DD/MM/YYYY")
            conta = st.selectbox("Conta / origem do dinheiro", list(contas), format_func=contas.get)
            tipo_cat = "despesa" if tipo == "Despesa" else "receita"
            opc = [c["id"] for c in d["categorias"] if c["tipo"] == tipo_cat]
            cat = st.selectbox("Categoria", opc, format_func=lambda i: nomes[i])
            if st.form_submit_button("Salvar", type="primary") and desc:
                repo.inserir("transacoes", {"data": dt.isoformat(), "descricao": desc,
                                            "valor": -val if tipo == "Despesa" else val,
                                            "conta_id": conta, "categoria_id": cat, "origem": "manual"})
                st.rerun()
    df = ins.montar_df(d["transacoes"], d["categorias"], d["contas"])
    if df.empty:
        st.info("Nenhum lançamento ainda.")
        return
    c1, c2 = st.columns(2)
    busca = c1.text_input("Buscar", placeholder="descrição…")
    filtro = c2.selectbox("Mostrar", ["Todos", "Sem categoria"])
    v = df.sort_values("data", ascending=False)
    if busca:
        v = v[v["descricao"].str.contains(busca, case=False, na=False)]
    if filtro == "Sem categoria":
        v = v[v["categoria"] == "Sem categoria"]
    st.caption(f"{len(v)} lançamentos")
    base = pd.DataFrame(d["transacoes"]).set_index("id")
    ed = pd.DataFrame({
        "id": v["id"], "data": v["data"].dt.date, "descricao": v["descricao"], "valor": v["valor"],
        "conta": v["conta"],
        "categoria": base.loc[v["id"], "categoria_id"].map(lambda i: nomes.get(i) if pd.notna(i) else None).values,
    }).head(300)
    editado = st.data_editor(
        ed, hide_index=True, use_container_width=True, height=420, key="ed_lanc",
        disabled=["id", "data", "descricao", "valor", "conta"],
        column_config={"id": None,
                       "valor": st.column_config.NumberColumn(format="R$ %.2f"),
                       "data": st.column_config.DateColumn(format="DD/MM/YYYY"),
                       "categoria": st.column_config.SelectboxColumn(options=sorted(nomes.values()))})
    inv = {n: i for i, n in nomes.items()}
    if st.button("Salvar categorias alteradas"):
        n = 0
        for (_, a), (_, b) in zip(ed.iterrows(), editado.iterrows()):
            if a["categoria"] != b["categoria"] and b["categoria"] in inv:
                repo.atualizar("transacoes", int(a["id"]), {"categoria_id": inv[b["categoria"]]}); n += 1
        st.success(f"{n} lançamentos atualizados."); st.rerun()
    with st.expander("Criar regra automática"):
        padrao = st.text_input("Quando a descrição contiver")
        alvo = st.selectbox("Aplicar categoria", list(nomes), format_func=nomes.get)
        if st.button("Salvar regra e aplicar aos sem categoria") and padrao.strip():
            repo.inserir("regras_categorizacao", {"padrao": padrao.strip().lower(), "categoria_id": alvo,
                                                   "prioridade": 50})
            st.success(f"{sv.recategorizar_sem_categoria(repo)} lançamentos categorizados.")


def pg_metas():
    repo = obter_repo()
    d = dados()
    st.title("Metas")
    with st.expander("➕ Nova meta"):
        with st.form("nova_meta", clear_on_submit=True):
            nome = st.text_input("Nome", placeholder="Viajar em 2028")
            alvo = st.number_input("Valor da meta (R$)", min_value=1.0, step=500.0, format="%.2f")
            prazo = st.date_input("Prazo", date(date.today().year + 2, 12, 31), format="DD/MM/YYYY")
            ja = st.number_input("Valor já guardado (R$)", min_value=0.0, step=100.0, format="%.2f")
            if st.form_submit_button("Criar meta", type="primary") and nome:
                m = repo.inserir("metas", {"nome": nome, "valor_alvo": alvo, "prazo": prazo.isoformat()})[0]
                if ja > 0:
                    repo.inserir("aportes_meta", {"meta_id": m["id"], "valor": ja,
                                                   "data": date.today().isoformat(), "observacao": "Saldo inicial"})
                st.rerun()
    if not d["metas"]:
        st.info("Nenhuma meta ainda. Crie a primeira acima.")
    for m in sorted(d["metas"], key=lambda x: x["prazo"]):
        g = sv.saldo_guardado(d["aportes_meta"], m["id"])
        r = mt.resumir_meta(float(m["valor_alvo"]), g, sv.para_data(m["prazo"]), sv.para_data(m["criado_em"]))
        cor = {"concluida": VERDE, "no_ritmo": AZUL, "atrasada": "#f2a600", "vencida": VERMELHO}[r.status]
        st.markdown(
            f'<div class="card"><b>{m["nome"]}</b> · <small>prazo {data_br(sv.para_data(m["prazo"]))} '
            f'({r.meses_restantes} meses)</small>{barra(r.progresso, cor)}'
            f'<b>{brl(r.guardado)}</b> de {brl(r.alvo)} ({pct(r.progresso)})<br>'
            f'<small>Faltam {brl(r.faltante)} · guardar <b>{brl(r.mensal_necessario)}/mês</b> · '
            f'{mt.ROTULO_STATUS[r.status]}</small></div>', unsafe_allow_html=True)
        with st.expander(f"Reservar / retirar — {m['nome']}"):
            with st.form(f"ap{m['id']}", clear_on_submit=True):
                v = st.number_input("Valor (negativo = retirada)", step=100.0, format="%.2f", key=f"v{m['id']}")
                obs = st.text_input("Observação", key=f"o{m['id']}")
                c1, c2 = st.columns(2)
                if c1.form_submit_button("Registrar", type="primary") and v != 0:
                    repo.inserir("aportes_meta", {"meta_id": m["id"], "valor": v, "observacao": obs,
                                                   "data": date.today().isoformat()}); st.rerun()
                if c2.form_submit_button("Excluir meta"):
                    repo.excluir("metas", m["id"]); st.rerun()
            hist = [a for a in d["aportes_meta"] if a["meta_id"] == m["id"]]
            if hist:
                st.dataframe(pd.DataFrame(hist)[["data", "valor", "observacao"]].sort_values("data", ascending=False),
                             hide_index=True, use_container_width=True)


def pg_dividas():
    repo = obter_repo()
    d = dados()
    st.title("Dívidas")
    with st.expander("➕ Novo contrato"):
        with st.form("nova_div", clear_on_submit=True):
            nome = st.text_input("Nome", placeholder="Empréstimo pessoal")
            credor = st.text_input("Credor")
            pv = st.number_input("Valor contratado (R$)", min_value=1.0, step=500.0, format="%.2f")
            n = st.number_input("Parcelas", min_value=1, value=12, step=1)
            taxa = st.number_input("Juros ao mês (%)", min_value=0.0, value=1.99, step=0.1, format="%.2f")
            sis = st.radio("Sistema", ["price", "sac"], horizontal=True,
                           format_func=lambda s: "Price (parcela fixa)" if s == "price" else "SAC (amortização fixa)")
            prim = st.date_input("Vencimento da 1ª parcela", date.today() + timedelta(days=30), format="DD/MM/YYYY")
            if st.form_submit_button("Salvar", type="primary") and nome:
                repo.inserir("dividas", {"nome": nome, "credor": credor, "valor_contratado": pv,
                                         "parcelas": int(n), "taxa_mensal": taxa, "sistema": sis,
                                         "data_primeira_parcela": prim.isoformat()}); st.rerun()
    ativas = [x for x in d["dividas"] if x["ativa"]]
    if not ativas:
        st.info("Nenhuma dívida cadastrada.")
    tot = 0.0
    for x in ativas:
        crono = dv.cronograma(float(x["valor_contratado"]), x["parcelas"], float(x["taxa_mensal"]),
                              x["sistema"], sv.para_data(x["data_primeira_parcela"]))
        pagos = sv.pagos_da_divida(d["pagamentos_divida"], x["id"])
        r = dv.resumir_divida(crono, pagos)
        tot += r.saldo_devedor
        prog = r.parcelas_pagas / r.parcelas_total
        atraso = f' · <span style="color:{VERMELHO}">🔴 {len(r.atrasadas)} em atraso</span>' if r.atrasadas else ""
        prox = f"próxima {brl(r.proxima.valor)} em {data_br(r.proxima.vencimento)}" if r.proxima else "quitada 🎉"
        st.markdown(
            f'<div class="card"><b>{x["nome"]}</b> <small>{x["credor"] or ""}</small>{barra(prog, AZUL)}'
            f'<b>Saldo devedor {brl(r.saldo_devedor)}</b><br>'
            f'<small>{r.parcelas_pagas}/{r.parcelas_total} parcelas · {prox}{atraso}<br>'
            f'Juros restantes {brl(r.juros_restantes)} · quitação {data_br(r.quitacao_prevista)}</small></div>',
            unsafe_allow_html=True)
        with st.expander(f"Detalhes — {x['nome']}"):
            if r.proxima and st.button(f"Registrar pagamento da parcela {r.proxima.numero}", key=f"pg{x['id']}"):
                repo.inserir("pagamentos_divida", {"divida_id": x["id"], "numero_parcela": r.proxima.numero,
                                                    "valor": r.proxima.valor, "data": date.today().isoformat()})
                st.rerun()
            if r.proxima:
                st.markdown("**Simular amortização extra**")
                extra = st.number_input("Valor extra (R$)", min_value=0.0, step=100.0, key=f"ex{x['id']}")
                if extra > 0:
                    restantes = r.parcelas_total - r.parcelas_pagas
                    for modo, rot in (("prazo", "Reduzir prazo"), ("parcela", "Reduzir parcela")):
                        s = dv.simular_amortizacao(r.saldo_devedor, restantes, float(x["taxa_mensal"]),
                                                   x["sistema"], extra, modo)
                        st.write(f"**{rot}:** {s.parcelas_depois} parcelas de {brl(s.parcela_depois)} · "
                                 f"economia de juros {brl(s.economia_juros)}")
            tabela = pd.DataFrame([{"nº": p.numero, "vencimento": data_br(p.vencimento), "parcela": brl(p.valor),
                                    "juros": brl(p.juros), "amortização": brl(p.amortizacao),
                                    "saldo": brl(p.saldo), "pago": "✅" if p.numero in pagos else ""}
                                   for p in crono])
            st.dataframe(tabela, hide_index=True, use_container_width=True)
            if st.button("Excluir dívida", key=f"del{x['id']}"):
                repo.excluir("dividas", x["id"]); st.rerun()
    if ativas:
        st.metric("Saldo devedor total", brl(tot))


def pg_fixas():
    repo = obter_repo()
    d = dados()
    st.title("Despesas fixas")
    hoje = date.today()
    nomes = sv.nomes_categorias(d["categorias"])
    with st.expander("➕ Nova despesa fixa"):
        with st.form("nova_fixa", clear_on_submit=True):
            nome = st.text_input("Nome", placeholder="Aluguel")
            val = st.number_input("Valor previsto (R$)", min_value=0.0, step=50.0, format="%.2f")
            dia = st.number_input("Dia do vencimento", 1, 31, 10)
            cat = st.selectbox("Categoria", [None] + [c["id"] for c in d["categorias"] if c["tipo"] == "despesa"],
                               format_func=lambda i: nomes.get(i, "—"))
            if st.form_submit_button("Salvar", type="primary") and nome:
                repo.inserir("despesas_fixas", {"nome": nome, "valor_previsto": val, "dia_vencimento": int(dia),
                                                "categoria_id": cat}); st.rerun()
    ref = st.date_input("Mês de referência", hoje.replace(day=1), format="DD/MM/YYYY").replace(day=1)
    sts = fx.status_do_mes(d["despesas_fixas"], d["pagamentos_fixas"], ref, hoje)
    if not sts:
        st.info("Nenhuma despesa fixa cadastrada.")
        return
    prev = sum(s.valor_previsto for s in sts)
    pago = sum(s.valor_pago or 0 for s in sts if s.status == "pago")
    c1, c2 = st.columns(2)
    c1.metric("Previsto no mês", brl(prev)); c2.metric("Já pago", brl(pago))
    atr = [s for s in sts if s.status == "atrasado"]
    if atr:
        st.error(f"{len(atr)} conta(s) em atraso: " + ", ".join(s.nome for s in atr))
    for s in sts:
        c1, c2 = st.columns([3, 1])
        extra = f" · pago em {data_br(s.data_pagamento)}" if s.status == "pago" else \
            (f" · {abs(s.dias)} dia(s) de atraso" if s.status == "atrasado" else "")
        c1.markdown(f"{fx.ICONE[s.status]} **{s.nome}** — {brl(s.valor_pago if s.status == 'pago' else s.valor_previsto)}"
                    f"<br><small>vence {data_br(s.vencimento)} · {fx.ROTULO[s.status]}{extra}</small>",
                    unsafe_allow_html=True)
        if s.status == "pago":
            if c2.button("Desfazer", key=f"u{s.id}"):
                for p in d["pagamentos_fixas"]:
                    if p["despesa_fixa_id"] == s.id and p["competencia"] == ref.isoformat():
                        repo.excluir("pagamentos_fixas", p["id"])
                st.rerun()
        elif c2.button("Pagar", key=f"p{s.id}"):
            repo.inserir("pagamentos_fixas", {"despesa_fixa_id": s.id, "competencia": ref.isoformat(),
                                               "valor_pago": s.valor_previsto, "data_pagamento": hoje.isoformat()})
            st.rerun()


def pg_cadastros():
    repo = obter_repo()
    d = dados()
    st.title("Cadastros")
    st.subheader("Contas")
    with st.form("nova_conta", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome", placeholder="Nubank conta")
        tipo = c2.selectbox("Tipo", ["corrente", "cartao", "vr", "va", "poupanca", "investimento", "dinheiro"])
        if st.form_submit_button("Adicionar conta") and nome:
            repo.inserir("contas", {"nome": nome, "tipo": tipo}); st.rerun()
    if d["contas"]:
        st.dataframe(pd.DataFrame(d["contas"])[["nome", "tipo"]], hide_index=True, use_container_width=True)
    st.subheader("Categorias")
    st.caption("Receitas e despesas entram nos indicadores; **transferências** (entre contas, pagamento de fatura, "
               "reservas) ficam de fora para não contar em dobro.")
    with st.form("nova_cat", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome da categoria/subcategoria")
        pais = {c["id"]: c["nome"] for c in d["categorias"] if not c["pai_id"]}
        pai = c2.selectbox("Dentro de", [None] + list(pais), format_func=lambda i: pais.get(i, "(categoria principal)"))
        tipo = st.radio("Tipo", ["despesa", "receita", "transferencia"], horizontal=True)
        if st.form_submit_button("Adicionar") and nome:
            if pai:
                tipo = next(c["tipo"] for c in d["categorias"] if c["id"] == pai)
            repo.inserir("categorias", {"nome": nome, "tipo": tipo, "pai_id": pai}); st.rerun()
    st.subheader("Regras de categorização")
    nomes = sv.nomes_categorias(d["categorias"])
    regras = repo.listar("regras_categorizacao")
    if regras:
        st.dataframe(pd.DataFrame([{"contém": r["padrao"], "categoria": nomes.get(r["categoria_id"])}
                                   for r in regras]), hide_index=True, use_container_width=True, height=250)


exigir_senha()
nav = st.navigation([
    st.Page(pg_cockpit, title="Cockpit", icon="📊", default=True),
    st.Page(pg_importar, title="Importar", icon="📥", url_path="importar"),
    st.Page(pg_lancamentos, title="Lançamentos", icon="🧾", url_path="lancamentos"),
    st.Page(pg_metas, title="Metas", icon="🎯", url_path="metas"),
    st.Page(pg_dividas, title="Dívidas", icon="📉", url_path="dividas"),
    st.Page(pg_fixas, title="Fixas", icon="📅", url_path="fixas"),
    st.Page(pg_cadastros, title="Cadastros", icon="⚙️", url_path="cadastros"),
], position="top")
nav.run()
