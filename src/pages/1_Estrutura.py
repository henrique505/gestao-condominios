""" tela de gerenciamento da Estrutura Física dos Condomínios:
- Condomínios
- Blocos
- Apartamentos
- Áreas Comuns

Segue o padrão visual e de tratamento de erros do sistema para facilitar o uso
por usuários leigos e demonstrar a integridade referencial das chaves estrangeiras.
"""
from datetime import date

import pandas as pd
import psycopg2
import streamlit as st
from psycopg2 import errors

from database import repo_estrutura as repo
from database.utils import validacao as val

st.set_page_config(page_title="Estrutura dos Condomínios", layout="wide")

ESTADOS_BRASIL = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA",
    "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN",
    "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]
DATA_MINIMA_INAUGURACAO = date(1900, 1, 1)


# funcoes auxiliares
def formatar_cnpj(cnpj_texto):
    # formata 14 dígitos no padrão XX.XXX.XXX/XXXX-XX (18 caracteres)
    digitos = val.somente_digitos(cnpj_texto)
    if len(digitos) != 14:
        return (cnpj_texto or "").strip()
    return f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}"

def cnpj_valido(cnpj_texto):
    # valida o tamanho e os dois dígitos verificadores oficiais do CNPJ
    digitos = val.somente_digitos(cnpj_texto)
    if len(digitos) != 14 or digitos == digitos[0] * 14:
        return False

    pesos_primeiro = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma_1 = sum(int(digitos[i]) * pesos_primeiro[i] for i in range(12))
    resto_1 = soma_1 % 11
    digito_1 = 0 if resto_1 < 2 else 11 - resto_1
    if digito_1 != int(digitos[12]):
        return False

    pesos_segundo = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma_2 = sum(int(digitos[i]) * pesos_segundo[i] for i in range(13))
    resto_2 = soma_2 % 11
    digito_2 = 0 if resto_2 < 2 else 11 - resto_2
    return digito_2 == int(digitos[13])

def validar_cnpj(cnpj_texto):
    # retorna uma lista de erros caso o CNPJ esteja vazio ou matematicamente inválido
    digitos = val.somente_digitos(cnpj_texto)
    if not digitos:
        return ["Informe o CNPJ do condomínio."]
    if len(digitos) != 14:
        return ["O CNPJ deve conter exatamente 14 dígitos numéricos."]
    if not cnpj_valido(digitos):
        return ["CNPJ inválido (os dígitos verificadores não conferem)."]
    return []

def validar_andar_no_bloco(andar_informado, max_andares_bloco, nome_bloco):
    # garante que o andar do apartamento esteja dentro do limite físico do bloco (0 = Térreo até max_andares_bloco)
    if andar_informado < 0:
        return ["O andar do apartamento não pode ser negativo (use 0 para Térreo)."]
    if max_andares_bloco is not None and andar_informado > max_andares_bloco:
        return [
            f"Andar inválido ({andar_informado}º): o '{nome_bloco}' possui apenas "
            f"{max_andares_bloco} andar(es)."
        ]
    return []

def mostrar_erros_validacao(lista_erros):
    # exibe todos os erros de preenchimento antes de enviar ao banco
    st.error("Corrija os seguintes campos antes de salvar:\n\n" + "\n".join(f"- {e}" for e in lista_erros))


def tratar_erro_banco(erro):
    # traduz exceções técnicas do postgreSQL pra mensagens claras ao usuário
    if isinstance(erro, errors.UniqueViolation):
        st.error("Já existe um registro cadastrado com essa mesma chave identificadora (CNPJ ou Número de Apartamento no Bloco).")
    elif isinstance(erro, errors.ForeignKeyViolation):
        st.error(
            "Operação bloqueada pela integridade referencial do banco: este registro "
            "possui outros itens dependentes (ex: blocos, apartamentos, moradores ou reservas) "
            "ou faz referência a um item inexistente."
        )
    elif isinstance(erro, errors.StringDataRightTruncation):
        st.error("Um dos textos digitados ultrapassou o limite máximo de caracteres permitido.")
    else:
        st.error(f"Erro inesperado no banco de dados: {erro}")


def finalizar_operacao(mensagem_sucesso):
    # guarda a mensagem de sucesso na sessão e recarrega a página limpa
    st.session_state["mensagem_sucesso_estrutura"] = mensagem_sucesso # fica guardada mesmo após a renderização
    st.rerun()


# exibe mensagem de sucesso caso alguma operação tenha acabado de ser concluída
if "mensagem_sucesso_estrutura" in st.session_state:
    st.success(st.session_state.pop("mensagem_sucesso_estrutura"))


# carregamento inicial dos dados do banco
try:
    lista_condominios = repo.listar_condominios()
    lista_blocos = repo.listar_blocos()
    lista_apartamentos = repo.listar_apartamentos()
    lista_areas_comuns = repo.listar_areas_comuns()
except (errors.UndefinedColumn, errors.UndefinedTable):
    st.error(
        "As tabelas do banco estão desatualizadas. "
        "Rode `python setup_banco.py --basico` na raiz do projeto e recarregue."
    )
    st.stop()
except psycopg2.Error as erro_conexao:
    st.error(f"Não foi possível conectar ao PostgreSQL: {erro_conexao}")
    st.stop()

# Dicionário auxiliar para consultar rapidamente os dados de qualquer bloco pelo seu código
# Estrutura de cada item em lista_blocos: (cod_bloco, idcondominio, nome_condominio, nome_bloco, qtd_andares, ano_construcao)
blocos_por_codigo = {b[0]: b for b in lista_blocos}

# metricas
st.title("Estrutura Física dos Condomínios")
st.caption("Gerencie condomínios, blocos, apartamentos e áreas comuns.")

col_m1, col_m2, col_m3, col_m4 = st.columns(4)
col_m1.metric("Condomínios", len(lista_condominios))
col_m2.metric("Blocos", len(lista_blocos))
col_m3.metric("Apartamentos", len(lista_apartamentos))
col_m4.metric("Áreas Comuns", len(lista_areas_comuns))

aba_condominios, aba_blocos, aba_apartamentos, aba_areas = st.tabs([
    "1. Condomínios",
    "2. Blocos",
    "3. Apartamentos",
    "4. Áreas Comuns",
])


# aba 1: condominios
with aba_condominios:
    st.subheader("Condomínios Cadastrados")

    if lista_condominios:
        df_condominios = pd.DataFrame(
            lista_condominios,
            columns=["CNPJ", "Nome", "Data de Inauguração", "Cidade", "Bairro", "Estado"],
        )
        st.dataframe(df_condominios, hide_index=True, use_container_width=True)
    else:
        st.info("Nenhum condomínio cadastrado ainda.")

    # cadastrar condominio
    with st.expander("Cadastrar novo condomínio", expanded=not lista_condominios):
        contador_cond = st.session_state.setdefault("cont_novo_condominio", 0)
        with st.form(f"form_novo_condominio_{contador_cond}", border=False):
            col_esq, col_dir = st.columns(2)
            cnpj_input = col_esq.text_input("CNPJ *", placeholder="00.000.000/0001-00", key=f"cond_cnpj_{contador_cond}")
            nome_input = col_dir.text_input("Nome do Condomínio *", max_chars=100, key=f"cond_nome_{contador_cond}")
            data_inaug_input = col_esq.date_input(
                "Data de inauguração", value=None, min_value=DATA_MINIMA_INAUGURACAO,
                max_value=date.today(), format="DD/MM/YYYY", key=f"cond_data_{contador_cond}",
            )
            cidade_input = col_dir.text_input("Cidade *", max_chars=100, key=f"cond_cidade_{contador_cond}")
            bairro_input = col_esq.text_input("Bairro *", max_chars=100, key=f"cond_bairro_{contador_cond}")
            estado_input = col_dir.selectbox("Estado (UF) *", ESTADOS_BRASIL, index=6, key=f"cond_uf_{contador_cond}")

            btn_salvar_cond = st.form_submit_button("Salvar Condomínio", type="primary")

        if btn_salvar_cond:
            erros = (
                validar_cnpj(cnpj_input)
                + val.erros_texto(nome_input, "o nome do condomínio", maximo=100)
                + val.erros_texto(cidade_input, "a cidade", maximo=100)
                + val.erros_texto(bairro_input, "o bairro", maximo=100)
            )
            if erros:
                mostrar_erros_validacao(erros)
            else:
                try:
                    repo.inserir_condominio(
                        formatar_cnpj(cnpj_input),
                        nome_input.strip(),
                        data_inaug_input,
                        cidade_input.strip(),
                        bairro_input.strip(),
                        estado_input,
                    )
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    st.session_state["cont_novo_condominio"] = contador_cond + 1
                    finalizar_operacao("Condomínio cadastrado com sucesso!")

    # edita ou exclui condominio
    if lista_condominios:
        with st.expander("Editar ou excluir condomínio"):
            opcoes_cond = {f"{c[1]} ({c[0]})": c for c in lista_condominios}
            rotulo_escolhido = st.selectbox("Selecione o condomínio", list(opcoes_cond), key="sel_edit_cond")
            cond_atual = opcoes_cond[rotulo_escolhido]
            cnpj_atual = cond_atual[0]

            with st.form(f"form_edit_condominio_{cnpj_atual}", border=False):
                col_esq, col_dir = st.columns(2)
                nome_edit = col_esq.text_input("Nome *", value=cond_atual[1], max_chars=100)
                data_edit = col_dir.date_input(
                    "Data de inauguração", value=cond_atual[2],
                    min_value=DATA_MINIMA_INAUGURACAO, max_value=date.today(), format="DD/MM/YYYY",
                )
                cidade_edit = col_esq.text_input("Cidade *", value=cond_atual[3], max_chars=100)
                bairro_edit = col_dir.text_input("Bairro *", value=cond_atual[4], max_chars=100)
                indice_uf = ESTADOS_BRASIL.index(cond_atual[5]) if cond_atual[5] in ESTADOS_BRASIL else 6
                estado_edit = col_dir.selectbox("Estado (UF) *", ESTADOS_BRASIL, index=indice_uf)

                btn_atualizar_cond = st.form_submit_button("Salvar Alterações", type="primary")

            if btn_atualizar_cond:
                erros = (
                    val.erros_texto(nome_edit, "o nome do condomínio", maximo=100)
                    + val.erros_texto(cidade_edit, "a cidade", maximo=100)
                    + val.erros_texto(bairro_edit, "o bairro", maximo=100)
                )
                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.atualizar_condominio(
                            cnpj_atual, nome_edit.strip(), data_edit,
                            cidade_edit.strip(), bairro_edit.strip(), estado_edit,
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        finalizar_operacao("Condomínio atualizado com sucesso!")

            st.divider()
            confirmar_del_cond = st.checkbox(
                f"Confirmo que desejo excluir o condomínio {cond_atual[1]}",
                key=f"chk_del_cond_{cnpj_atual}",
            )
            if st.button("Excluir Condomínio", disabled=not confirmar_del_cond, key=f"btn_del_cond_{cnpj_atual}"):
                try:
                    repo.excluir_condominio(cnpj_atual)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    finalizar_operacao("Condomínio excluído com sucesso!")


# aba 2 blocos
with aba_blocos:
    st.subheader("Blocos Cadastrados")

    if lista_blocos:
        df_blocos = pd.DataFrame(
            [(b[0], b[2], b[3], b[4], b[5]) for b in lista_blocos],
            columns=["Código (ID)", "Condomínio", "Nome do Bloco", "Qtd. Andares", "Ano de Construção"],
        )
        st.dataframe(df_blocos, hide_index=True, use_container_width=True)
    else:
        st.info("Nenhum bloco cadastrado ainda.")

    mapa_condominios = {f"{c[1]} ({c[0]})": c[0] for c in lista_condominios}
    ano_atual = date.today().year

    # cadastra bloco
    with st.expander("Cadastrar novo bloco", expanded=not lista_blocos):
        if not mapa_condominios:
            st.warning("Cadastre primeiro um condomínio na Aba 1 antes de criar blocos.")
        else:
            contador_bloco = st.session_state.setdefault("cont_novo_bloco", 0)
            with st.form(f"form_novo_bloco_{contador_bloco}", border=False):
                col_esq, col_dir = st.columns(2)
                cond_rotulo = col_esq.selectbox("Condomínio *", list(mapa_condominios), key=f"bloco_cond_{contador_bloco}")
                nome_bloco_input = col_dir.text_input("Nome do Bloco *", placeholder="Ex: Bloco A", max_chars=50, key=f"bloco_nome_{contador_bloco}")
                andares_input = col_esq.number_input("Quantidade de andares", min_value=1, max_value=200, value=5, step=1, key=f"bloco_andares_{contador_bloco}")
                ano_const_input = col_dir.number_input("Ano de construção", min_value=1900, max_value=ano_atual + 5, value=ano_atual, step=1, key=f"bloco_ano_{contador_bloco}")

                btn_salvar_bloco = st.form_submit_button("Salvar Bloco", type="primary")

            if btn_salvar_bloco:
                cnpj_sel = mapa_condominios[cond_rotulo]
                erros = val.erros_texto(nome_bloco_input, "o nome do bloco", maximo=50)
                if not erros and repo.existe_bloco_com_mesmo_nome(cnpj_sel, nome_bloco_input):
                    erros.append(f"Já existe um bloco chamado '{nome_bloco_input.strip()}' neste condomínio.")
                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.inserir_bloco(
                            cnpj_sel,
                            nome_bloco_input.strip(),
                            int(andares_input),
                            int(ano_const_input),
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        st.session_state["cont_novo_bloco"] = contador_bloco + 1
                        finalizar_operacao("Bloco cadastrado com sucesso!")

    # edita ou exclui blloco
    if lista_blocos and mapa_condominios:
        with st.expander("Editar ou excluir bloco"):
            opcoes_blocos = {f"[{b[0]}] {b[3]} — {b[2]}": b for b in lista_blocos}
            bloco_rotulo_sel = st.selectbox("Selecione o bloco", list(opcoes_blocos), key="sel_edit_bloco")
            bloco_atual = opcoes_blocos[bloco_rotulo_sel]
            cod_bloco_atual = bloco_atual[0]

            lista_rotulos_cond = list(mapa_condominios)
            indice_cond_atual = next(
                (i for i, r in enumerate(lista_rotulos_cond) if mapa_condominios[r] == bloco_atual[1]), 0
            )

            with st.form(f"form_edit_bloco_{cod_bloco_atual}", border=False):
                col_esq, col_dir = st.columns(2)
                cond_edit = col_esq.selectbox("Condomínio *", lista_rotulos_cond, index=indice_cond_atual)
                nome_bloco_edit = col_dir.text_input("Nome do Bloco *", value=bloco_atual[3] or "", max_chars=50)
                andares_edit = col_esq.number_input("Quantidade de andares", min_value=1, max_value=200, value=int(bloco_atual[4] or 1), step=1)
                ano_edit = col_dir.number_input("Ano de construção", min_value=1900, max_value=ano_atual + 5, value=int(bloco_atual[5] or ano_atual), step=1)

                btn_atualizar_bloco = st.form_submit_button("Salvar Alterações", type="primary")

            if btn_atualizar_bloco:
                cnpj_edit = mapa_condominios[cond_edit]
                erros = val.erros_texto(nome_bloco_edit, "o nome do bloco", maximo=50)
                if not erros and repo.existe_bloco_com_mesmo_nome(cnpj_edit, nome_bloco_edit,
                                                                  ignorar_cod_bloco=cod_bloco_atual):
                    erros.append(f"Já existe outro bloco chamado '{nome_bloco_edit.strip()}' neste condomínio.")

                # proteção contra inconsistência: impede reduzir andares abaixo de apartamentos já existentes
                maior_andar_existente = repo.obter_maior_andar_ocupado_no_bloco(cod_bloco_atual)
                if int(andares_edit) < maior_andar_existente:
                    erros.append(
                        f"Não é possível reduzir para {int(andares_edit)} andar(es), pois já existe "
                        f"apartamento cadastrado no {maior_andar_existente}º andar deste bloco."
                    )
                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.atualizar_bloco(
                            cod_bloco_atual,
                            cnpj_edit,
                            nome_bloco_edit.strip(),
                            int(andares_edit),
                            int(ano_edit),
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        finalizar_operacao("Bloco atualizado com sucesso!")

            st.divider()
            confirmar_del_bloco = st.checkbox(
                f"Confirmo que desejo excluir o {bloco_atual[3]} (Cód. {cod_bloco_atual})",
                key=f"chk_del_bloco_{cod_bloco_atual}",
            )
            if st.button("Excluir Bloco", disabled=not confirmar_del_bloco, key=f"btn_del_bloco_{cod_bloco_atual}"):
                try:
                    repo.excluir_bloco(cod_bloco_atual)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    finalizar_operacao("Bloco excluído com sucesso!")


# aba 3 apartamentos
with aba_apartamentos:
    st.subheader("Apartamentos Cadastrados")

    if lista_apartamentos:
        df_apartamentos = pd.DataFrame(
            [(a[4], a[2] or f"Bloco {a[1]}", a[0], a[5], a[6], a[7], a[8]) for a in lista_apartamentos],
            columns=["Condomínio", "Bloco", "Nº Apartamento", "Andar", "Vagas", "Quartos", "Banheiros"],
        )
        st.dataframe(df_apartamentos, hide_index=True, use_container_width=True)
    else:
        st.info("Nenhum apartamento cadastrado ainda.")

    mapa_blocos = {
        f"{b[2]} — {b[3] or f'Bloco {b[0]}'} (Máx. {b[4] or '?'} andares)": b[0]
        for b in lista_blocos
    }

    # cadastra apartamento
    with st.expander("Cadastrar novo apartamento", expanded=not lista_apartamentos):
        if not mapa_blocos:
            st.warning("Cadastre primeiro um bloco na Aba 2 antes de criar apartamentos.")
        else:
            contador_apto = st.session_state.setdefault("cont_novo_apto", 0)

            # o seletor do bloco fica FORA do st.form para que o limite máximo de andares
            # seja atualizado dinamicamente na tela assim que o usuário trocar de bloco
            bloco_escolhido = st.selectbox(
                "Condomínio / Bloco *",
                list(mapa_blocos),
                key=f"apto_bloco_{contador_apto}",
            )
            cod_bloco_selecionado = mapa_blocos[bloco_escolhido]
            info_bloco_selecionado = blocos_por_codigo[cod_bloco_selecionado]
            nome_bloco_sel = info_bloco_selecionado[3] or f"Bloco {cod_bloco_selecionado}"
            max_andares_bloco = info_bloco_selecionado[4] if info_bloco_selecionado[4] is not None else 200

            with st.form(f"form_novo_apto_{contador_apto}", border=False):
                col_esq, col_dir = st.columns(2)
                num_apto_input = col_esq.number_input("Número do Apartamento *", min_value=1, max_value=99999, value=101, step=1, key=f"apto_num_{contador_apto}")
                andar_apto_input = col_dir.number_input(
                    f"Andar * (0 = Térreo, máx. {max_andares_bloco})",
                    min_value=0,
                    max_value=int(max_andares_bloco),
                    value=min(1, int(max_andares_bloco)),
                    step=1,
                    key=f"apto_andar_{contador_apto}_{cod_bloco_selecionado}",
                )
                vagas_input = col_esq.number_input("Vagas de garagem", min_value=0, max_value=20, value=1, step=1, key=f"apto_vagas_{contador_apto}")
                quartos_input = col_dir.number_input("Quantidade de quartos", min_value=0, max_value=20, value=2, step=1, key=f"apto_quartos_{contador_apto}")
                banheiros_input = col_esq.number_input("Quantidade de banheiros", min_value=1, max_value=20, value=1, step=1, key=f"apto_banheiros_{contador_apto}")

                btn_salvar_apto = st.form_submit_button("Salvar Apartamento", type="primary")

            if btn_salvar_apto:
                erros = validar_andar_no_bloco(int(andar_apto_input), info_bloco_selecionado[4], nome_bloco_sel)
                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.inserir_apartamento(
                            int(num_apto_input),
                            cod_bloco_selecionado,
                            int(andar_apto_input),
                            int(vagas_input),
                            int(quartos_input),
                            int(banheiros_input),
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        st.session_state["cont_novo_apto"] = contador_apto + 1
                        finalizar_operacao("Apartamento cadastrado com sucesso!")

    # edita ou exclui apartamento
    if lista_apartamentos:
        with st.expander("Editar ou excluir apartamento"):
            opcoes_aptos = {f"{a[4]} | {a[2] or f'Bloco {a[1]}'} | Apto {a[0]}": a for a in lista_apartamentos}
            apto_rotulo_sel = st.selectbox("Selecione o apartamento", list(opcoes_aptos), key="sel_edit_apto")
            apto_atual = opcoes_aptos[apto_rotulo_sel]
            num_apto_atual, cod_bloco_apto_atual = apto_atual[0], apto_atual[1]

            info_bloco_edit = blocos_por_codigo.get(cod_bloco_apto_atual)
            nome_bloco_edit_apto = (info_bloco_edit[3] if info_bloco_edit else None) or f"Bloco {cod_bloco_apto_atual}"
            max_andares_edit = info_bloco_edit[4] if (info_bloco_edit and info_bloco_edit[4] is not None) else 200

            st.caption(
                f"Editando Apartamento {num_apto_atual} ({nome_bloco_edit_apto} - {apto_atual[4]}). "
                f"Limite do bloco: {max_andares_edit} andar(es)."
            )

            with st.form(f"form_edit_apto_{num_apto_atual}_{cod_bloco_apto_atual}", border=False):
                col_esq, col_dir = st.columns(2)
                andar_inicial_edit = min(max(int(apto_atual[5] or 0), 0), int(max_andares_edit))
                andar_edit = col_esq.number_input(
                    f"Andar * (0 = Térreo, máx. {max_andares_edit})",
                    min_value=0,
                    max_value=int(max_andares_edit),
                    value=andar_inicial_edit,
                    step=1,
                )
                vagas_edit = col_dir.number_input("Vagas de garagem", min_value=0, max_value=20, value=int(apto_atual[6] or 0), step=1)
                quartos_edit = col_esq.number_input("Quantidade de quartos", min_value=0, max_value=20, value=int(apto_atual[7] or 0), step=1)
                banheiros_edit = col_dir.number_input("Quantidade de banheiros", min_value=1, max_value=20, value=int(apto_atual[8] or 1), step=1)

                btn_atualizar_apto = st.form_submit_button("Salvar Alterações", type="primary")

            if btn_atualizar_apto:
                limite_real = info_bloco_edit[4] if info_bloco_edit else None
                erros = validar_andar_no_bloco(int(andar_edit), limite_real, nome_bloco_edit_apto)
                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.atualizar_apartamento(
                            num_apto_atual, cod_bloco_apto_atual,
                            int(andar_edit), int(vagas_edit), int(quartos_edit), int(banheiros_edit),
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        finalizar_operacao("Apartamento atualizado com sucesso!")

            st.divider()
            confirmar_del_apto = st.checkbox(
                f"Confirmo que desejo excluir o Apartamento {num_apto_atual} ({nome_bloco_edit_apto})",
                key=f"chk_del_apto_{num_apto_atual}_{cod_bloco_apto_atual}",
            )
            if st.button(
                "Excluir Apartamento",
                disabled=not confirmar_del_apto,
                key=f"btn_del_apto_{num_apto_atual}_{cod_bloco_apto_atual}",
            ):
                try:
                    repo.excluir_apartamento(num_apto_atual, cod_bloco_apto_atual)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    finalizar_operacao("Apartamento excluído com sucesso!")

# aba 4 areas comuns
with aba_areas:
    st.subheader("Áreas Comuns Cadastradas")

    if lista_areas_comuns:
        df_areas = pd.DataFrame(
            [
                (
                    ac[0],
                    ac[2],
                    ac[3],
                    ac[4],
                    f"R$ {ac[5]:.2f}" if ac[5] is not None else "R$ 0.00",
                    "Sim (Ocupada)" if ac[6] else "Não (Livre)",
                )
                for ac in lista_areas_comuns
            ],
            columns=["Código (ID)", "Condomínio", "Área Comum", "Capacidade", "Taxa de Uso", "Ocupada?"],
        )
        st.dataframe(df_areas, hide_index=True, use_container_width=True)
    else:
        st.info("Nenhuma área comum cadastrada ainda.")

    # cadastra area comum
    with st.expander("Cadastrar nova área comum", expanded=not lista_areas_comuns):
        if not mapa_condominios:
            st.warning("Cadastre primeiro um condomínio na Aba 1 antes de criar áreas comuns.")
        else:
            contador_area = st.session_state.setdefault("cont_nova_area", 0)
            with st.form(f"form_nova_area_{contador_area}", border=False):
                col_esq, col_dir = st.columns(2)
                cond_area_sel = col_esq.selectbox("Condomínio *", list(mapa_condominios), key=f"area_cond_{contador_area}")
                nome_area_input = col_dir.text_input("Nome da Área Comum *", placeholder="Ex: Salão de Festas", max_chars=100, key=f"area_nome_{contador_area}")
                capacidade_input = col_esq.number_input("Capacidade máxima (pessoas)", min_value=1, max_value=1000, value=30, step=1, key=f"area_cap_{contador_area}")
                taxa_input = col_dir.number_input("Valor da taxa de uso (R$)", min_value=0.0, max_value=50000.0, value=100.0, step=10.0, format="%.2f", key=f"area_taxa_{contador_area}")
                ocupado_input = st.checkbox("Iniciar marcada como ocupada", value=False, key=f"area_ocup_{contador_area}")

                btn_salvar_area = st.form_submit_button("Salvar Área Comum", type="primary")

            if btn_salvar_area:
                cnpj_area = mapa_condominios[cond_area_sel]
                erros = val.erros_texto(nome_area_input, "o nome da área comum", maximo=100)
                if not erros and repo.existe_area_com_mesmo_nome(cnpj_area, nome_area_input):
                    erros.append(f"Já existe uma área comum chamada '{nome_area_input.strip()}' neste condomínio.")

                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.inserir_area_comum(
                            cnpj_area,
                            nome_area_input.strip(),
                            int(capacidade_input),
                            float(taxa_input),
                            ocupado_input,
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        st.session_state["cont_nova_area"] = contador_area + 1
                        finalizar_operacao("Área comum cadastrada com sucesso!")

    # edita ou exclui uma area comum
    if lista_areas_comuns and mapa_condominios:
        with st.expander("Editar ou excluir área comum"):
            opcoes_areas = {f"[{ac[0]}] {ac[3]} — {ac[2]}": ac for ac in lista_areas_comuns}
            area_rotulo_sel = st.selectbox("Selecione a área comum", list(opcoes_areas), key="sel_edit_area")
            area_atual = opcoes_areas[area_rotulo_sel]
            cod_area_atual = area_atual[0]

            lista_rotulos_cond = list(mapa_condominios)
            indice_cond_area = next(
                (i for i, r in enumerate(lista_rotulos_cond) if mapa_condominios[r] == area_atual[1]), 0
            )

            with st.form(f"form_edit_area_{cod_area_atual}", border=False):
                col_esq, col_dir = st.columns(2)
                cond_area_edit = col_esq.selectbox("Condomínio *", lista_rotulos_cond, index=indice_cond_area)
                nome_area_edit = col_dir.text_input("Nome da Área Comum *", value=area_atual[3], max_chars=100)
                capacidade_edit = col_esq.number_input("Capacidade máxima", min_value=1, max_value=1000, value=int(area_atual[4] or 10), step=1)
                taxa_edit = col_dir.number_input("Valor da taxa de uso (R$)", min_value=0.0, max_value=50000.0, value=float(area_atual[5] or 0.0), step=10.0, format="%.2f")
                ocupado_edit = st.checkbox("Área ocupada", value=bool(area_atual[6]))

                btn_atualizar_area = st.form_submit_button("Salvar Alterações", type="primary")

            if btn_atualizar_area:
                cnpj_area_edit = mapa_condominios[cond_area_edit]
                erros = val.erros_texto(nome_area_edit, "o nome da área comum", maximo=100)
                if not erros and repo.existe_area_com_mesmo_nome(cnpj_area_edit, nome_area_edit, ignorar_cod_area=cod_area_atual):
                    erros.append(f"Já existe outra área comum chamada '{nome_area_edit.strip()}' neste condomínio.")

                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.atualizar_area_comum(
                            cod_area_atual,
                            cnpj_area_edit,
                            nome_area_edit.strip(),
                            int(capacidade_edit),
                            float(taxa_edit),
                            ocupado_edit,
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        finalizar_operacao("Área comum atualizada com sucesso!")

            st.divider()
            confirmar_del_area = st.checkbox(
                f"Confirmo que desejo excluir a área '{area_atual[3]}' (Cód. {cod_area_atual})",
                key=f"chk_del_area_{cod_area_atual}",
            )
            if st.button("Excluir Área Comum", disabled=not confirmar_del_area, key=f"btn_del_area_{cod_area_atual}"):
                try:
                    repo.excluir_area_comum(cod_area_atual)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    finalizar_operacao("Área comum excluída com sucesso!")