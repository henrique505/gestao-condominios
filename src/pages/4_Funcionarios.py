"""tela de RH, funcionarios, cargos, ligacao funcionario x cargo (tem) e relatorios das views"""
from datetime import date
from decimal import Decimal, InvalidOperation

import pandas as pd
import psycopg2
import streamlit as st
from psycopg2 import errors

from database.utils import validacao as val
from database import repo_rh as repo

st.set_page_config(page_title="Funcionários", layout="wide")

DATA_MINIMA = date(1950, 1, 1)
SALARIO_MAXIMO = Decimal("99999999.99")  # decimal(10,2)

st.session_state.setdefault("n_form", 0)  # muda a chave dos formularios pra limpar os campos


# auxiliares
def dinheiro(valor):
    """formata em reais, 1234.5 vira R$ 1.234,50"""
    if valor is None:
        return "—"
    texto = f"{Decimal(valor):,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def concluir(texto):
    """guarda a mensagem de sucesso, limpa os formularios e recarrega a pagina"""
    st.session_state["mensagem"] = texto
    st.session_state["n_form"] += 1
    st.rerun()


def mostrar_erros(erros):
    st.error("Corrija antes de salvar:\n\n" + "\n".join(f"- {e}" for e in erros))


def tratar_erro(erro):
    """traduz os erros do postgresql para mensagens que o usuario entende"""
    if isinstance(erro, errors.UniqueViolation):
        st.error("Esse funcionário já está ligado a esse cargo.")
    elif isinstance(erro, errors.ForeignKeyViolation):
        st.error(
            "Operação bloqueada pela integridade referencial: o registro está ligado "
            "a outros dados (por exemplo, o cargo ainda tem funcionários) ou aponta "
            "para algo que não existe."
        )
    elif isinstance(erro, errors.NumericValueOutOfRange):
        st.error("O valor informado é maior do que o banco aceita.")
    elif isinstance(erro, errors.StringDataRightTruncation):
        st.error("Um dos campos é maior do que o permitido.")
    else:
        st.error(f"Erro no banco de dados: {erro}")


def ler_salario(texto):
    """aceita 2500, 2500.50 ou 2.500,50, devolve (decimal, erros)"""
    t = (texto or "").strip().replace("R$", "").replace(" ", "")
    if not t:
        return None, ["Informe o salário base."]
    if "," in t:  # formato brasileiro, ponto de milhar e virgula decimal
        t = t.replace(".", "").replace(",", ".")
    try:
        valor = Decimal(t)
    except InvalidOperation:
        return None, ["Salário inválido (exemplo: 2500,00)."]
    if not valor.is_finite() or valor <= 0:
        return None, ["O salário base deve ser maior que zero."]
    if valor > SALARIO_MAXIMO:
        return None, ["O salário base é maior do que o permitido."]
    return valor.quantize(Decimal("0.01")), []


def erros_data_contratacao(data):
    if data is None:
        return ["Informe a data de contratação."]
    if data > date.today():
        return ["A data de contratação não pode estar no futuro."]
    return []


if "mensagem" in st.session_state:
    st.success(st.session_state.pop("mensagem"))

try:
    condominios = repo.listar_condominios()
    cargos = repo.listar_cargos()
    funcionarios = repo.listar_funcionarios()
    ligacoes = repo.listar_tem()
except (errors.UndefinedColumn, errors.UndefinedTable):
    st.error(
        "O banco de dados está desatualizado em relação ao código. "
        "Na raiz do projeto, rode `python setup_banco.py --basico` e recarregue a página."
    )
    st.stop()
except psycopg2.Error as e:
    st.error(
        f"Não foi possível acessar o banco de dados: {e}\n\n"
        "Confira se o PostgreSQL está rodando e se o arquivo `.env` está correto."
    )
    st.stop()

nomes_cond = {c[0]: c[1] for c in condominios}
nomes_cargo = {c[0]: c[1] for c in cargos}
k = st.session_state["n_form"]

st.title("Funcionários, cargos e relatórios")
m1, m2, m3 = st.columns(3)
m1.metric("Funcionários", len(funcionarios))
m2.metric("Cargos", len(cargos))
m3.metric("Ligações funcionário × cargo", len(ligacoes))

aba_func, aba_cargo, aba_tem, aba_rel = st.tabs(
    ["Funcionários", "Cargos", "Funcionário × Cargo", "Relatórios (views)"]
)

# aba funcionarios
with aba_func:
    if funcionarios:
        tabela = pd.DataFrame(
            [(f[0], f[1], f[4], f[2].strftime("%d/%m/%Y") if f[2] else "—", f[5] or "sem cargo")
             for f in funcionarios],
            columns=["Matrícula", "Nome", "Condomínio", "Contratação", "Cargos"],
        )
        st.dataframe(tabela, hide_index=True, width="stretch")
    else:
        st.info("Nenhum funcionário cadastrado ainda.")

    with st.expander("Cadastrar funcionário", expanded=not funcionarios):
        if not condominios:
            st.info("Cadastre um condomínio antes de cadastrar funcionários.")
        else:
            with st.form(f"form_novo_func_{k}", border=False):
                c1, c2 = st.columns(2)
                nome = c1.text_input("Nome *", max_chars=100, key=f"f_nome_{k}")
                cnpj = c2.selectbox("Condomínio *", list(nomes_cond), format_func=nomes_cond.get, key=f"f_cond_{k}")
                contratacao = c1.date_input(
                    "Data de contratação *", value=None, min_value=DATA_MINIMA,
                    max_value=date.today(), format="DD/MM/YYYY", key=f"f_data_{k}",
                )
                cargo_ini = c2.selectbox(
                    "Cargo inicial (opcional)", [None] + list(nomes_cargo),
                    format_func=lambda x: "Sem cargo" if x is None else nomes_cargo[x],
                    key=f"f_cargo_{k}",
                )
                enviar = st.form_submit_button("Salvar funcionário", type="primary")
            if enviar:
                erros = val.erros_nome(nome) + erros_data_contratacao(contratacao)
                if erros:
                    mostrar_erros(erros)
                else:
                    try:
                        mat = repo.inserir_funcionario(cnpj, nome.strip(), contratacao, cargo_ini)
                    except psycopg2.Error as e:
                        tratar_erro(e)
                    else:
                        concluir(f"Funcionário cadastrado com a matrícula {mat}.")

    if funcionarios:
        with st.expander("Editar ou excluir funcionário"):
            opcoes = {f"{f[0]} - {f[1]}": f for f in funcionarios}
            f = opcoes[st.selectbox("Escolha o funcionário", list(opcoes), key="f_escolhido")]
            mat = f[0]
            lista_cnpj = list(nomes_cond)
            with st.form(f"form_edit_func_{mat}", border=False):
                c1, c2 = st.columns(2)
                nome_e = c1.text_input("Nome *", value=f[1], max_chars=100, key=f"fe_nome_{mat}")
                cnpj_e = c2.selectbox(
                    "Condomínio *", lista_cnpj, format_func=nomes_cond.get,
                    index=lista_cnpj.index(f[3]) if f[3] in lista_cnpj else 0, key=f"fe_cond_{mat}",
                )
                data_e = c1.date_input(
                    "Data de contratação *", value=f[2], min_value=DATA_MINIMA,
                    max_value=date.today(), format="DD/MM/YYYY", key=f"fe_data_{mat}",
                )
                salvar = st.form_submit_button("Salvar alterações", type="primary")
            if salvar:
                erros = val.erros_nome(nome_e) + erros_data_contratacao(data_e)
                if erros:
                    mostrar_erros(erros)
                else:
                    try:
                        repo.atualizar_funcionario(mat, cnpj_e, nome_e.strip(), data_e)
                    except psycopg2.Error as e:
                        tratar_erro(e)
                    else:
                        concluir("Funcionário atualizado.")

            st.caption("Ao excluir o funcionário, as ligações dele com cargos também são apagadas.")
            ok = st.checkbox(f"Confirmo a exclusão de {f[1]}", key=f"conf_del_func_{mat}")
            if st.button("Excluir funcionário", disabled=not ok, key="btn_del_func"):
                try:
                    repo.excluir_funcionario(mat)
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir("Funcionário excluído.")

# aba cargos
with aba_cargo:
    if cargos:
        tabela = pd.DataFrame(
            [(c[0], c[1], dinheiro(c[2]), c[3]) for c in cargos],
            columns=["Nº", "Descrição", "Salário base", "Funcionários"],
        )
        st.dataframe(tabela, hide_index=True, width="stretch")
    else:
        st.info("Nenhum cargo cadastrado ainda.")

    with st.expander("Cadastrar cargo", expanded=not cargos):
        with st.form(f"form_novo_cargo_{k}", border=False):
            c1, c2 = st.columns(2)
            desc = c1.text_input("Descrição *", max_chars=100, key=f"c_desc_{k}")
            sal = c2.text_input("Salário base (R$) *", placeholder="2500,00", key=f"c_sal_{k}")
            enviar = st.form_submit_button("Salvar cargo", type="primary")
        if enviar:
            salario, erros_sal = ler_salario(sal)
            erros = val.erros_texto(desc, "a descrição", maximo=100) + erros_sal
            if not erros and repo.existe_cargo_com_descricao(desc):
                erros.append("Já existe um cargo com essa descrição.")
            if erros:
                mostrar_erros(erros)
            else:
                try:
                    num = repo.inserir_cargo(desc.strip(), salario)
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir(f"Cargo cadastrado com o número {num}.")

    if cargos:
        with st.expander("Editar ou excluir cargo"):
            opcoes = {f"{c[0]} - {c[1]}": c for c in cargos}
            c = opcoes[st.selectbox("Escolha o cargo", list(opcoes), key="c_escolhido")]
            num = c[0]
            with st.form(f"form_edit_cargo_{num}", border=False):
                c1, c2 = st.columns(2)
                desc_e = c1.text_input("Descrição *", value=c[1], max_chars=100, key=f"ce_desc_{num}")
                sal_e = c2.text_input(
                    "Salário base (R$) *", value=f"{c[2]:.2f}".replace(".", ",") if c[2] is not None else "",
                    key=f"ce_sal_{num}",
                )
                salvar = st.form_submit_button("Salvar alterações", type="primary")
            if salvar:
                salario, erros_sal = ler_salario(sal_e)
                erros = val.erros_texto(desc_e, "a descrição", maximo=100) + erros_sal
                if not erros and repo.existe_cargo_com_descricao(desc_e, ignorar_id=num):
                    erros.append("Já existe outro cargo com essa descrição.")
                if erros:
                    mostrar_erros(erros)
                else:
                    try:
                        repo.atualizar_cargo(num, desc_e.strip(), salario)
                    except psycopg2.Error as e:
                        tratar_erro(e)
                    else:
                        concluir("Cargo atualizado.")

            if c[3] > 0:
                st.caption(f"Este cargo tem {c[3]} funcionário(s). Remova as ligações antes de excluir.")
            ok = st.checkbox(f"Confirmo a exclusão do cargo {c[1]}", key=f"conf_del_cargo_{num}")
            if st.button("Excluir cargo", disabled=not ok, key="btn_del_cargo"):
                try:
                    repo.excluir_cargo(num)
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir("Cargo excluído.")

# aba tem
with aba_tem:
    st.caption("A tabela Tem liga cada funcionário aos seus cargos (um funcionário pode ter mais de um).")
    if ligacoes:
        tabela = pd.DataFrame(
            [(t[0], t[1], t[2], t[3], dinheiro(t[4])) for t in ligacoes],
            columns=["Matrícula", "Funcionário", "Nº cargo", "Cargo", "Salário base"],
        )
        st.dataframe(tabela, hide_index=True, width="stretch")
    else:
        st.info("Nenhuma ligação entre funcionário e cargo ainda.")

    with st.expander("Ligar funcionário a um cargo", expanded=not ligacoes):
        if not funcionarios or not cargos:
            st.info("Cadastre pelo menos um funcionário e um cargo antes.")
        else:
            with st.form(f"form_novo_tem_{k}", border=False):
                c1, c2 = st.columns(2)
                func_t = c1.selectbox(
                    "Funcionário *", [f[0] for f in funcionarios],
                    format_func=lambda m: next(f"{f[0]} - {f[1]}" for f in funcionarios if f[0] == m),
                    key=f"t_func_{k}",
                )
                cargo_t = c2.selectbox("Cargo *", list(nomes_cargo), format_func=nomes_cargo.get, key=f"t_cargo_{k}")
                enviar = st.form_submit_button("Ligar", type="primary")
            if enviar:
                try:
                    repo.inserir_tem(func_t, cargo_t)
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir("Funcionário ligado ao cargo.")

    if ligacoes:
        with st.expander("Trocar cargo ou remover ligação"):
            opcoes = {f"{t[1]} → {t[3]}": t for t in ligacoes}
            t = opcoes[st.selectbox("Escolha a ligação", list(opcoes), key="t_escolhido")]
            chave = f"{t[0]}_{t[2]}"
            novo = st.selectbox(
                "Novo cargo", list(nomes_cargo), format_func=nomes_cargo.get,
                index=list(nomes_cargo).index(t[2]), key=f"te_novo_{chave}",
            )
            b1, b2, _ = st.columns([1.3, 1.3, 4])
            if b1.button("Trocar cargo", type="primary", key=f"btn_troca_{chave}"):
                if novo == t[2]:
                    st.warning("Escolha um cargo diferente do atual.")
                else:
                    try:
                        repo.atualizar_tem(t[0], t[2], novo)
                    except psycopg2.Error as e:
                        tratar_erro(e)
                    else:
                        concluir("Cargo trocado.")
            ok = st.checkbox("Confirmo a remoção da ligação", key=f"conf_del_tem_{chave}")
            if b2.button("Remover", disabled=not ok, key=f"btn_del_tem_{chave}"):
                try:
                    repo.excluir_tem(t[0], t[2])
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir("Ligação removida.")

# aba relatorios
with aba_rel:
    st.caption("Estes relatórios vêm direto de views do banco (02_views_procs_triggers.sql).")
    try:
        r_func = repo.relatorio_funcionarios()
        r_mor = repo.relatorio_moradores()
        r_folha = repo.folha_por_condominio()
    except psycopg2.Error as e:
        st.error(f"Não foi possível carregar as views: {e}")
        st.stop()

    st.subheader("Funcionários e cargos")
    st.caption("View vw_relatorio_funcionarios")
    if r_func:
        st.dataframe(pd.DataFrame(
            [(r[0], r[1], r[2], r[3].strftime("%d/%m/%Y") if r[3] else "—", r[4] or "sem cargo", dinheiro(r[5]))
             for r in r_func],
            columns=["Matrícula", "Funcionário", "Condomínio", "Contratação", "Cargo", "Salário base"],
        ), hide_index=True, width="stretch")
    else:
        st.info("Sem dados.")

    st.subheader("Folha base por condomínio")
    st.caption("View vw_folha_por_condominio")
    if r_folha:
        st.dataframe(pd.DataFrame(
            [(r[1], r[2], dinheiro(r[3])) for r in r_folha],
            columns=["Condomínio", "Funcionários", "Folha base total"],
        ), hide_index=True, width="stretch")
    else:
        st.info("Sem dados.")

    st.subheader("Moradores e apartamentos")
    st.caption("View vw_relatorio_moradores")
    if r_mor:
        st.dataframe(pd.DataFrame(
            [(val.formatar_cpf(r[0]), r[1], r[2] or "—", r[4], r[5], r[6] or "—", r[7], r[8], r[9], r[10], r[11])
             for r in r_mor],
            columns=["CPF", "Morador", "E-mail", "Idade", "Condomínio", "Bloco", "Apto", "Andar",
                     "Quartos", "Telefones", "Veículos"],
        ), hide_index=True, width="stretch")
    else:
        st.info("Sem dados.")