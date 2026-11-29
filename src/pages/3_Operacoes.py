"""tela de operações diárias do condomínio:
- Aba 1: reservas de áreas comuns(demonstra a Trigger atualiza_ocupacao_area)
- Aba 2: cadastro de visitantes
- Aba 3: controle de visitas/portaria(demonstra a Procedure registrar_saida_visita)"""
from datetime import date, datetime, time

import pandas as pd
import psycopg2
import streamlit as st
from psycopg2 import errors

from database import repo_operacoes as repo
from database.utils import validacao as val

st.set_page_config(page_title="Operações: Reservas e Visitas", layout="wide")


# funções auxiliares de interface e validação


def mostrar_erros_validacao(lista_erros):
    # exibe todos os erros de preenchimento antes de enviar ao banco
    st.error("Corrija os seguintes problemas antes de continuar:\n\n" + "\n".join(f"- {e}" for e in lista_erros))


def tratar_erro_banco(erro):
    # traduz exceções técnicas do PostgreSQL para mensagens compreensíveis ao usuário
    if isinstance(erro, errors.UniqueViolation):
        st.error("Já existe um registro cadastrado com essa mesma chave (mesmo CPF, reserva duplicada ou mesma visita no mesmo horário).")
    elif isinstance(erro, errors.ForeignKeyViolation):
        st.error(
            "Operação bloqueada pela integridade referencial: este registro está vinculado "
            "a outras tabelas (ex: visitante com visitas no histórico) ou aponta para um "
            "item inexistente."
        )
    elif isinstance(erro, errors.CheckViolation):
        st.error("Os horários ou dados informados violam as regras de integridade do banco (ex: horário de término deve ser maior que o de início).")
    elif isinstance(erro, errors.RaiseException):
        # captura mensagens disparadas explicitamente por RAISE EXCEPTION dentro da Procedure
        st.error(f"Aviso do banco de dados: {erro.pgerror}")
    else:
        st.error(f"Erro inesperado no PostgreSQL: {erro}")


def finalizar_operacao(mensagem_sucesso):
    # guarda a mensagem de sucesso na sessão e recarrega a página mantendo a aba ativa
    st.session_state["mensagem_sucesso_operacoes"] = mensagem_sucesso
    st.rerun()


if "mensagem_sucesso_operacoes" in st.session_state:
    st.success(st.session_state.pop("mensagem_sucesso_operacoes"))


# carregamento inicial dos dados

try:
    lista_moradores = repo.listar_moradores_com_condominio()
    lista_areas = repo.listar_areas_comuns_disponiveis()
    lista_reservas = repo.listar_reservas()
    lista_visitantes = repo.listar_visitantes()
    lista_apartamentos = repo.listar_apartamentos_para_visita()
    lista_visitas = repo.listar_visitas()
except (errors.UndefinedColumn, errors.UndefinedTable, errors.UndefinedFunction):
    st.error(
        "O banco de dados precisa ser atualizado com as tabelas, triggers e procedures. "
        "Rode `python setup_banco.py --basico` na raiz do projeto e recarregue."
    )
    st.stop()
except psycopg2.Error as erro_conexao:
    st.error(f"Não foi possível conectar ao PostgreSQL: {erro_conexao}")
    st.stop()

# conta quantas visitas estão em aberto no momento exato (Data_hora_saida IS NULL)
visitas_em_andamento = [v for v in lista_visitas if v[7] is None]

# métricas

st.title("Operações: Reservas e Controle de Portaria")
st.caption("Gerencie reservas de áreas comuns, cadastro de visitantes e fluxo de entrada/saída.")

col_m1, col_m2, col_m3, col_m4 = st.columns(4)
col_m1.metric("Reservas Ativas", len(lista_reservas))
col_m2.metric("Áreas Ocupadas (Trigger)", sum(1 for a in lista_areas if a[4]))
col_m3.metric("Visitantes Cadastrados", len(lista_visitantes))
col_m4.metric("Visitantes no Condomínio Agora", len(visitas_em_andamento))

# navegação persistente via session_state 
OPCOES_ABAS = [
    "1. Reservas de Áreas Comuns",
    "2. Visitantes",
    "3. Controle de Visitas (Portaria)",
]
aba_selecionada = st.radio(
    "Navegação",
    OPCOES_ABAS,
    horizontal=True,
    label_visibility="collapsed",
    key="aba_ativa_operacoes",
)
st.divider()



# ABA 1: reservas áreas comuns(demostração TRIGGER)

if aba_selecionada == OPCOES_ABAS[0]:
    st.subheader("Reservas Cadastradas")
    st.info(
        "💡 **Regra Automática (Trigger):** Ao criar uma reserva, o banco de dados dispara a trigger "
        "`atualiza_ocupacao_area`, alterando automaticamente o status da área comum para **Ocupada**. "
        "Ao excluir a última reserva daquela área, ela volta para **Livre**."
    )

    if lista_reservas:
        df_reservas = pd.DataFrame(
            [
                (
                    r[5],
                    r[3],
                    "Ocupada" if r[4] else "Livre",
                    f"{r[1]} ({val.formatar_cpf(r[0])})",
                    r[6].strftime("%d/%m/%Y") if r[6] else "",
                    f"{r[6].strftime('%H:%M')} às {r[7].strftime('%H:%M')}" if (r[6] and r[7]) else "",
                    r[8].strftime("%d/%m/%Y") if r[8] else "",
                )
                for r in lista_reservas
            ],
            columns=["Condomínio", "Área Comum", "Status da Área", "Morador Solicitante", "Data", "Horário (Início - Fim)", "Data do Pedido"],
        )
        st.dataframe(df_reservas, hide_index=True, use_container_width=True)
    else:
        st.caption("Nenhuma reserva registrada até o momento.")

    # nova reserva
    with st.expander("Nova reserva de área comum", expanded=not lista_reservas):
        if not lista_moradores or not lista_areas:
            st.warning("É necessário ter pelo menos um morador e uma área comum cadastrados para fazer reservas.")
        else:
            cont_res = st.session_state.setdefault("cont_nova_reserva", 0)

            # seletor do morador fora do form para filtrar apenas as áreas comuns do condomínio dele
            opcoes_moradores = {
                f"{m[1]} — Apto {m[2]} ({m[4]} | {m[6]})": m
                for m in lista_moradores
            }
            morador_rotulo = st.selectbox(
                "Morador Solicitante *",
                list(opcoes_moradores),
                key=f"res_morador_{cont_res}",
            )
            morador_sel = opcoes_moradores[morador_rotulo]
            cpf_sel = morador_sel[0]
            cnpj_cond_morador = morador_sel[5]

            # filtra somente as áreas comuns pertencentes ao mesmo condomínio do morador
            areas_do_condominio = [a for a in lista_areas if a[5] == cnpj_cond_morador]

            if not areas_do_condominio:
                st.warning(f"O condomínio '{morador_sel[6]}' ainda não possui áreas comuns cadastradas.")
            else:
                opcoes_areas_cond = {
                    f"{a[1]} (Cap.: {a[2] or '-'} pessoas | Taxa: R$ {a[3] or 0:.2f} | {'Ocupada' if a[4] else 'Livre'})": a[0]
                    for a in areas_do_condominio
                }

                # área comum e data ficam fora do form para verificar disponibilidade em tempo real ao mudar a data
                col_sel_area, col_sel_data = st.columns([2, 1])
                area_rotulo = col_sel_area.selectbox(
                    "Área Comum do Condomínio *",
                    list(opcoes_areas_cond),
                    key=f"res_area_{cont_res}",
                )
                data_evento = col_sel_data.date_input(
                    "Data da Reserva *",
                    value=date.today(),
                    min_value=date.today(),
                    format="DD/MM/YYYY",
                    key=f"res_data_{cont_res}",
                )

                cod_area_sel = opcoes_areas_cond[area_rotulo]
                reservas_no_dia = repo.listar_reservas_area_na_data(cod_area_sel, data_evento)

                if reservas_no_dia:
                    periodos_ocupados = ", ".join(
                        f"{dt_ini.strftime('%H:%M')} às {dt_fim.strftime('%H:%M')} ({nome_m})"
                        for dt_ini, dt_fim, nome_m in reservas_no_dia
                    )
                    st.warning(
                        f"⚠️ **Período(s) Ocupado(s) em {data_evento.strftime('%d/%m/%Y')}:** "
                        f"{periodos_ocupados}. Escolha um horário fora desse(s) intervalo(s)."
                    )
                else:
                    st.success(
                        f"✅ **Data Livre:** Nenhuma reserva encontrada para esta área no dia "
                        f"**{data_evento.strftime('%d/%m/%Y')}**."
                    )

                with st.form(f"form_nova_reserva_{cont_res}", border=False):
                    col_d1, col_d2, col_d3 = st.columns(3)
                    hora_inicio = col_d1.time_input("Horário de Início *", value=time(18, 0), step=1800, key=f"res_hora_ini_{cont_res}")
                    hora_fim = col_d2.time_input("Horário de Término *", value=time(22, 0), step=1800, key=f"res_hora_fim_{cont_res}")
                    data_pedido = col_d3.date_input("Data do Pedido *", value=date.today(), max_value=date.today(), format="DD/MM/YYYY", key=f"res_pedido_{cont_res}")

                    btn_salvar_reserva = st.form_submit_button("Confirmar Reserva", type="primary")

                if btn_salvar_reserva:
                    dt_inicio_combinada = datetime.combine(data_evento, hora_inicio).replace(second=0, microsecond=0)
                    dt_fim_combinada = datetime.combine(data_evento, hora_fim).replace(second=0, microsecond=0)

                    erros = []
                    if dt_fim_combinada <= dt_inicio_combinada:
                        erros.append("O horário de término deve ser posterior ao horário de início.")
                    if data_pedido > data_evento:
                        erros.append("A data do pedido não pode ser posterior à data do evento reservado.")
                    if not erros and repo.existe_conflito_horario_reserva(cod_area_sel, dt_inicio_combinada, dt_fim_combinada):
                        erros.append(
                            f"Conflito de horário: esta área já está reservada durante o período de "
                            f"{hora_inicio.strftime('%H:%M')} às {hora_fim.strftime('%H:%M')}."
                        )

                    if erros:
                        mostrar_erros_validacao(erros)
                    else:
                        try:
                            repo.inserir_reserva(cpf_sel, cod_area_sel, dt_inicio_combinada, dt_fim_combinada, data_pedido)
                        except psycopg2.Error as erro:
                            tratar_erro_banco(erro)
                        else:
                            st.session_state["cont_nova_reserva"] = cont_res + 1
                            finalizar_operacao("Reserva realizada! A Trigger marcou a área comum como Ocupada.")

    # eitar/cancelar reserva
    if lista_reservas:
        opcoes_res_edit = {
            f"{r[3]} ({r[5]}) — {r[1]} em {r[6].strftime('%d/%m/%Y')} ({r[6].strftime('%H:%M')} às {r[7].strftime('%H:%M')})": r
            for r in lista_reservas
        }
        manter_aberto_res = any(
            st.session_state.get(k, False)
            for k in st.session_state
            if str(k).startswith("chk_del_res_")
        )
        with st.expander("Editar ou cancelar reserva", expanded=manter_aberto_res):
            res_escolhida_rotulo = st.selectbox("Selecione a reserva", list(opcoes_res_edit), key="sel_edit_res")
            res_atual = opcoes_res_edit[res_escolhida_rotulo]
            cpf_res, cod_area_res, data_hora_res, data_hora_fim_res = (
                res_atual[0],
                res_atual[2],
                res_atual[6],
                res_atual[7],
            )

            with st.form(f"form_edit_reserva_{cpf_res}_{cod_area_res}_{data_hora_res}", border=False):
                col_ed1, col_ed2 = st.columns(2)
                nova_data_ev = col_ed1.date_input(
                    "Data da Reserva *",
                    value=data_hora_res.date(),
                    format="DD/MM/YYYY",
                )
                nova_data_ped = col_ed2.date_input(
                    "Data do Pedido *",
                    value=res_atual[8],
                    max_value=date.today(),
                    format="DD/MM/YYYY",
                )

                col_eh1, col_eh2 = st.columns(2)
                nova_hora_ini = col_eh1.time_input(
                    "Horário de Início *",
                    value=data_hora_res.time(),
                    step=1800,
                )
                nova_hora_fim = col_eh2.time_input(
                    "Horário de Término *",
                    value=data_hora_fim_res.time(),
                    step=1800,
                )

                btn_atualizar_res = st.form_submit_button("Salvar Alterações", type="primary")

            if btn_atualizar_res:
                novo_inicio_comb = datetime.combine(nova_data_ev, nova_hora_ini).replace(second=0, microsecond=0)
                novo_fim_comb = datetime.combine(nova_data_ev, nova_hora_fim).replace(second=0, microsecond=0)

                erros_edit = []
                if novo_fim_comb <= novo_inicio_comb:
                    erros_edit.append("O horário de término deve ser posterior ao horário de início.")
                if nova_data_ped > nova_data_ev:
                    erros_edit.append("A data do pedido não pode ser posterior à data da reserva.")
                if not erros_edit and repo.existe_conflito_horario_reserva(
                    cod_area_res,
                    novo_inicio_comb,
                    novo_fim_comb,
                    ignorar_cpf=cpf_res,
                    ignorar_data_hora_inicio=data_hora_res,
                ):
                    erros_edit.append(
                        f"Conflito de horário: já existe outra reserva para esta área entre "
                        f"{nova_hora_ini.strftime('%H:%M')} e {nova_hora_fim.strftime('%H:%M')} neste dia."
                    )

                if erros_edit:
                    mostrar_erros_validacao(erros_edit)
                else:
                    try:
                        repo.atualizar_reserva(
                            cpf_res,
                            cod_area_res,
                            data_hora_res,
                            novo_inicio_comb,
                            novo_fim_comb,
                            nova_data_ped,
                        )
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        finalizar_operacao("Reserva atualizada com sucesso!")

            st.divider()
            chave_chk_res = f"chk_del_res_{cpf_res}_{cod_area_res}_{data_hora_res}"
            confirmar_del_res = st.checkbox(
                f"Confirmo o cancelamento da reserva de {res_atual[1]} ({res_atual[3]})",
                key=chave_chk_res,
            )
            if st.button(
                "Cancelar / Excluir Reserva",
                disabled=not confirmar_del_res,
                key=f"btn_del_res_{cpf_res}_{cod_area_res}_{data_hora_res}",
            ):
                try:
                    repo.excluir_reserva(cpf_res, cod_area_res, data_hora_res)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    st.session_state.pop(chave_chk_res, None)
                    finalizar_operacao("Reserva cancelada! A Trigger atualizou a disponibilidade da área comum.")

# ABA 2: cadastro visitantes

elif aba_selecionada == OPCOES_ABAS[1]:
    st.subheader("Visitantes Cadastrados")

    if lista_visitantes:
        df_visitantes = pd.DataFrame(
            [(val.formatar_cpf(v[0]), v[1]) for v in lista_visitantes],
            columns=["CPF", "Nome Completo"],
        )
        st.dataframe(df_visitantes, hide_index=True, use_container_width=True)
    else:
        st.info("Nenhum visitante cadastrado ainda.")

    # cadastrar visitante
    with st.expander("Cadastrar novo visitante", expanded=not lista_visitantes):
        cont_vis = st.session_state.setdefault("cont_novo_visitante", 0)
        with st.form(f"form_novo_visitante_{cont_vis}", border=False):
            col_esq, col_dir = st.columns(2)
            cpf_vis_input = col_esq.text_input("CPF *", placeholder="000.000.000-00", key=f"vis_cpf_{cont_vis}")
            nome_vis_input = col_dir.text_input("Nome Completo *", max_chars=100, key=f"vis_nome_{cont_vis}")
            btn_salvar_vis = st.form_submit_button("Salvar Visitante", type="primary")

        if btn_salvar_vis:
            erros = val.erros_cpf(cpf_vis_input) + val.erros_nome(nome_vis_input)
            if erros:
                mostrar_erros_validacao(erros)
            else:
                try:
                    repo.inserir_visitante(val.somente_digitos(cpf_vis_input), nome_vis_input.strip())
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    st.session_state["cont_novo_visitante"] = cont_vis + 1
                    finalizar_operacao("Visitante cadastrado com sucesso!")

    # eitar/excluir visitante
    if lista_visitantes:
        with st.expander("Editar ou excluir visitante"):
            opcoes_vis_edit = {f"{v[1]} (CPF: {val.formatar_cpf(v[0])})": v for v in lista_visitantes}
            vis_escolhido_rotulo = st.selectbox("Selecione o visitante", list(opcoes_vis_edit), key="sel_edit_vis")
            vis_atual = opcoes_vis_edit[vis_escolhido_rotulo]
            cpf_vis_atual = vis_atual[0]

            with st.form(f"form_edit_visitante_{cpf_vis_atual}", border=False):
                st.caption(f"CPF: {val.formatar_cpf(cpf_vis_atual)} (Chave primária não editável)")
                nome_vis_edit = st.text_input("Nome Completo *", value=vis_atual[1], max_chars=100)
                btn_atualizar_vis = st.form_submit_button("Salvar Alterações", type="primary")

            if btn_atualizar_vis:
                erros = val.erros_nome(nome_vis_edit)
                if erros:
                    mostrar_erros_validacao(erros)
                else:
                    try:
                        repo.atualizar_visitante(cpf_vis_atual, nome_vis_edit.strip())
                    except psycopg2.Error as erro:
                        tratar_erro_banco(erro)
                    else:
                        finalizar_operacao("Dados do visitante atualizados com sucesso!")

            st.divider()
            confirmar_del_vis = st.checkbox(
                f"Confirmo que desejo excluir o visitante {vis_atual[1]} (CPF {val.formatar_cpf(cpf_vis_atual)})",
                key=f"chk_del_vis_{cpf_vis_atual}",
            )
            if st.button("Excluir Visitante", disabled=not confirmar_del_vis, key=f"btn_del_vis_{cpf_vis_atual}"):
                try:
                    repo.excluir_visitante(cpf_vis_atual)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    finalizar_operacao("Visitante excluído com sucesso!")



# ABA 3: controle visitas/portaria(demostração PROCEDURE)

elif aba_selecionada == OPCOES_ABAS[2]:
    st.subheader("Visitantes Atualmente no Condomínio (Em Aberto)")
    st.info(
        "💡 **Ação Automática (Procedure):** Clique no botão **Registrar Saída Agora** ao lado de "
        "qualquer visitante em aberto para executar `CALL registrar_saida_visita(...)` no PostgreSQL."
    )

    if visitas_em_andamento:
        for idx, v in enumerate(visitas_em_andamento):
            num_apto, id_bloco, nome_bloco, nome_cond, cpf_vis, nome_vis, dt_entrada, _dt_saida = v
            with st.container(border=True):
                c_info, c_acao = st.columns([4, 1.5])
                with c_info:
                    st.markdown(f"**{nome_vis}** (CPF: `{val.formatar_cpf(cpf_vis)}`)")
                    st.caption(
                        f"Destino: **{nome_cond}** · {nome_bloco or f'Bloco {id_bloco}'} · "
                        f"Apto **{num_apto}** | Entrada: `{dt_entrada.strftime('%d/%m/%Y %H:%M:%S')}`"
                    )
                with c_acao:
                    if st.button(
                        "Registrar Saída Agora",
                        key=f"btn_saida_proc_{idx}_{cpf_vis}_{num_apto}_{id_bloco}",
                        type="primary",
                        icon=":material/logout:",
                    ):
                        try:
                            repo.registrar_saida_visita_via_procedure(
                                num_apto, id_bloco, cpf_vis, dt_entrada
                            )
                        except psycopg2.Error as erro:
                            tratar_erro_banco(erro)
                        else:
                            finalizar_operacao(
                                f"Saída de {nome_vis} registrada com sucesso via Stored Procedure!"
                            )
    else:
        st.caption("Nenhum visitante dentro do condomínio no momento.")

    st.divider()

    # registrar nova entrada de visitante
    with st.expander("Registrar nova entrada de visitante", expanded=not lista_visitas):
        if not lista_visitantes or not lista_apartamentos:
            st.warning("Cadastre pelo menos um visitante (Aba 2) e um apartamento antes de registrar uma visita.")
        else:
            cont_visita = st.session_state.setdefault("cont_nova_visita", 0)
            opcoes_vis_entrada = {f"{v[1]} (CPF: {val.formatar_cpf(v[0])})": v[0] for v in lista_visitantes}
            opcoes_aptos_entrada = {
                f"{a[4]} — {a[2] or f'Bloco {a[1]}'} — Apto {a[0]}": (a[0], a[1])
                for a in lista_apartamentos
            }

            with st.form(f"form_nova_visita_{cont_visita}", border=False):
                col_e1, col_e2 = st.columns(2)
                vis_sel_rotulo = col_e1.selectbox("Visitante *", list(opcoes_vis_entrada), key=f"visita_vis_{cont_visita}")
                apto_sel_rotulo = col_e2.selectbox("Apartamento Destino *", list(opcoes_aptos_entrada), key=f"visita_apto_{cont_visita}")

                agora = datetime.now().replace(microsecond=0)
                data_ent_input = col_e1.date_input("Data de Entrada *", value=agora.date(), max_value=date.today(), format="DD/MM/YYYY", key=f"visita_dt_{cont_visita}")
                hora_ent_input = col_e2.time_input("Hora de Entrada *", value=agora.time(), step=60, key=f"visita_hr_{cont_visita}")

                btn_registrar_entrada = st.form_submit_button("Registrar Entrada", type="primary")

            if btn_registrar_entrada:
                cpf_escolhido = opcoes_vis_entrada[vis_sel_rotulo]
                num_apto_esc, id_bloco_esc = opcoes_aptos_entrada[apto_sel_rotulo]
                dt_entrada_combinada = datetime.combine(data_ent_input, hora_ent_input).replace(microsecond=0)

                try:
                    repo.inserir_visita(num_apto_esc, id_bloco_esc, cpf_escolhido, dt_entrada_combinada, None)
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    st.session_state["cont_nova_visita"] = cont_visita + 1
                    finalizar_operacao("Entrada de visitante registrada com sucesso!")

    # histórico de visitas e exclusão
    st.subheader("Histórico Geral de Visitas")
    if lista_visitas:
        df_visitas = pd.DataFrame(
            [
                (
                    v[3],
                    v[2] or f"Bloco {v[1]}",
                    v[0],
                    f"{v[5]} ({val.formatar_cpf(v[4])})",
                    v[6].strftime("%d/%m/%Y %H:%M:%S") if v[6] else "",
                    v[7].strftime("%d/%m/%Y %H:%M:%S") if v[7] else "Em andamento",
                )
                for v in lista_visitas
            ],
            columns=["Condomínio", "Bloco", "Apto", "Visitante (CPF)", "Entrada", "Saída"],
        )
        st.dataframe(df_visitas, hide_index=True, use_container_width=True)

        with st.expander("Excluir registro do histórico de visitas"):
            opcoes_visitas_del = {
                f"{v[5]} (CPF {val.formatar_cpf(v[4])}) — Apto {v[0]} ({v[3]}) em {v[6].strftime('%d/%m/%Y %H:%M:%S')}": v
                for v in lista_visitas
            }
            visita_del_rotulo = st.selectbox("Selecione o registro de visita", list(opcoes_visitas_del), key="sel_del_visita")
            visita_del = opcoes_visitas_del[visita_del_rotulo]

            confirmar_del_visita = st.checkbox(
                "Confirmo a exclusão permanente deste registro de acesso",
                key="chk_del_visita_hist",
            )
            if st.button("Excluir Registro de Visita", disabled=not confirmar_del_visita, key="btn_del_visita_hist"):
                try:
                    repo.excluir_visita(visita_del[0], visita_del[1], visita_del[4], visita_del[6])
                except psycopg2.Error as erro:
                    tratar_erro_banco(erro)
                else:
                    finalizar_operacao("Registro de visita excluído com sucesso.")
    else:
        st.caption("Nenhum registro de visita encontrado.")
