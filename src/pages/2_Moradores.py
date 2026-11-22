"""tela de moradores (com foto e telefones) e veiculos"""
import math
from datetime import date

import pandas as pd
import psycopg2
import streamlit as st
from psycopg2 import errors

from database.utils import validacao as val
from database import repo_moradores as repo

st.set_page_config(page_title="Moradores", layout="wide")

LIMITE_FOTO = 2 * 1024 * 1024  # 2 mb
POR_PAGINA = 8
DATA_MINIMA = date(1900, 1, 1)
TIPOS_FOTO = ["png", "jpg", "jpeg"]
SEXOS = {"F": "Feminino", "M": "Masculino"}

for _chave, _padrao in {"novo_morador": False, "editando": None, "excluindo": None}.items():
    st.session_state.setdefault(_chave, _padrao)


# auxiliares
def abrir(novo=False, editando=None, excluindo=None):
    """muda o que esta aberto na tela, formulario novo, edicao ou confirmacao"""
    st.session_state.update(novo_morador=novo, editando=editando, excluindo=excluindo)
    st.rerun()


def concluir(texto):
    """fecha tudo, guarda a mensagem de sucesso e recarrega a pagina"""
    st.session_state.update(novo_morador=False, editando=None, excluindo=None, mensagem=texto)
    st.rerun()


def mostrar_erros(erros):
    st.error("Corrija antes de salvar:\n\n" + "\n".join(f"- {e}" for e in erros))


def tratar_erro(erro):
    """traduz os erros do postgresql para mensagens que o usuario entende"""
    if isinstance(erro, errors.UniqueViolation):
        st.error("Já existe um registro com essa chave (CPF, placa ou telefone repetido).")
    elif isinstance(erro, errors.ForeignKeyViolation):
        st.error(
            "Operação bloqueada pela integridade referencial: o registro está ligado "
            "a outros dados (por exemplo, o morador tem reservas) ou aponta para algo "
            "que não existe."
        )
    elif isinstance(erro, errors.CheckViolation):
        st.error("Algum dado está fora do formato aceito pelo banco (CPF ou telefone).")
    elif isinstance(erro, errors.StringDataRightTruncation):
        st.error("Um dos campos é maior do que o permitido.")
    else:
        st.error(f"Erro no banco de dados: {erro}")


def mostrar_foto(foto, largura, legenda=None):
    """mostra a foto e avisa se estiver corrompida em vez de quebrar a pagina"""
    try:
        st.image(foto, width=largura, caption=legenda)
    except Exception:
        st.caption("Foto corrompida")


def campo_telefone(rotulo, chave, onde=st):
    """campo unico de telefone, sem max_chars porque o contador confunde e corta numero colado
    quem limpa e valida o numero e o montar_telefone
    """
    return onde.text_input(
        rotulo, placeholder="(61) 99999-0000", key=chave,
        help="Digite com DDD. Pode colar em qualquer formato, ex.: (61) 99999-0000.",
    )


def validar_telefones(campos):
    """campos e uma lista de (rotulo, texto), devolve (telefones validos, erros)"""
    telefones, erros = [], []
    for rotulo, texto in campos:
        telefone, problemas = val.montar_telefone(texto)
        erros += [f"{rotulo}: {p}" for p in problemas]
        if telefone and not problemas:
            telefones.append(telefone)
    if len(set(telefones)) != len(telefones):
        erros.append("Há telefones repetidos.")
    return telefones, erros


if "mensagem" in st.session_state:
    st.success(st.session_state.pop("mensagem"))

try:
    locais = repo.listar_locais_apartamentos()
    moradores = repo.listar_moradores()
    telefones_por_cpf = repo.listar_telefones_por_morador()
    veiculos = repo.listar_veiculos()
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


# o apartamento e identificado pelo par numero e bloco, o 101 existe em varios blocos
locais_por_apto = {(l[0], l[1]): l for l in locais}


def seletor_apartamento(chave, apto_atual=None):
    """condominio, bloco e apartamento em cascata, devolve o par (numero, bloco) ou none se nao tiver apartamento

    fica fora do st.form porque widget dentro de form so atualiza ao enviar
    e a lista de blocos precisa mudar assim que troca o condominio
    """
    atual = locais_por_apto.get(apto_atual)  # (num, cod_bloco, bloco, cnpj, condominio)
    c1, c2, c3 = st.columns(3)

    condominios = {}
    for _num, _cod, _bloco, cnpj, nome_cond in locais:
        condominios.setdefault(cnpj, nome_cond)
    cnpjs = list(condominios)
    cnpj_sel = c1.selectbox(
        "Condomínio *", cnpjs, format_func=condominios.get,
        index=cnpjs.index(atual[3]) if atual and atual[3] in cnpjs else 0,
        key=f"{chave}_cond",
    )

    blocos = {}
    for _num, cod, nome_bloco, cnpj, _nome_cond in locais:
        if cnpj == cnpj_sel:
            blocos.setdefault(cod, nome_bloco or f"Bloco {cod}")
    cods = list(blocos)
    bloco_sel = c2.selectbox(
        "Bloco *", cods, format_func=blocos.get,
        index=cods.index(atual[1]) if atual and atual[1] in cods else 0,
        key=f"{chave}_bloco",
    )

    numeros = [l[0] for l in locais if l[1] == bloco_sel]
    numero = c3.selectbox(
        "Apartamento *", numeros,
        index=numeros.index(atual[0]) if atual and atual[1] == bloco_sel else 0,
        key=f"{chave}_apto",
    )
    return None if numero is None else (numero, bloco_sel)


# formularios de morador
def formulario_novo():
    k = st.session_state.setdefault("n_cad_morador", 0)
    with st.container(border=True):
        st.markdown("#### Novo morador")
        if not locais:
            st.warning("Cadastre condomínio, bloco e apartamento antes de cadastrar moradores.")
            if st.button("Fechar", key="fechar_novo"):
                abrir()
            return

        apto = seletor_apartamento(f"n_{k}")
        with st.form(f"form_novo_morador_{k}", border=False):
            c1, c2 = st.columns(2)
            cpf = c1.text_input("CPF *", placeholder="000.000.000-00", key=f"n_cpf_{k}")
            nome = c2.text_input("Nome completo *", max_chars=100, key=f"n_nome_{k}")
            email = c1.text_input("E-mail", max_chars=100, key=f"n_email_{k}")
            nascimento = c2.date_input(
                "Data de nascimento *", value=None, min_value=DATA_MINIMA,
                max_value=date.today(), format="DD/MM/YYYY", key=f"n_nasc_{k}",
            )
            sexo = c1.selectbox("Sexo *", list(SEXOS), format_func=SEXOS.get, key=f"n_sexo_{k}")
            t1 = campo_telefone("Telefone principal", f"n_t1_{k}", c1)
            t2 = campo_telefone("Telefone secundário (opcional)", f"n_t2_{k}", c2)
            foto = st.file_uploader("Foto (PNG ou JPEG, até 2 MB)", type=TIPOS_FOTO, key=f"n_foto_{k}")
            b1, b2, _ = st.columns([1, 1, 4])
            salvar = b1.form_submit_button("Salvar", type="primary")
            cancelar = b2.form_submit_button("Cancelar")

        if cancelar:
            abrir()
        if salvar:
            dados_foto = foto.getvalue() if foto else None
            telefones, erros_tel = validar_telefones(
                [("Telefone principal", t1), ("Telefone secundário", t2)]
            )
            erros = (
                val.erros_cpf(cpf)
                + ([] if apto is not None else ["Escolha um apartamento."])
                + val.erros_nome(nome)
                + val.erros_email(email)
                + val.erros_data_nascimento(nascimento)
                + erros_tel
                + val.erros_foto(dados_foto, LIMITE_FOTO)
            )
            if erros:
                mostrar_erros(erros)
                return
            try:
                repo.inserir_morador(
                    val.somente_digitos(cpf), nome.strip(), email.strip(), sexo,
                    nascimento, apto[0], apto[1], dados_foto, telefones,
                )
            except psycopg2.Error as e:
                tratar_erro(e)
            else:
                st.session_state["n_cad_morador"] = k + 1
                concluir("Morador cadastrado com sucesso.")


def formulario_edicao(m, telefones, foto_atual):
    cpf, nome, email, sexo, nascimento, apto, _tem_foto, _idade, bloco_apto = m
    n = st.session_state.setdefault("n_edit_morador", 0)

    st.markdown(f"#### Editando {nome}")
    st.caption(f"CPF {val.formatar_cpf(cpf)} (o CPF não pode ser alterado)")
    if foto_atual:
        mostrar_foto(foto_atual, 120, "Foto atual")

    apto_e = seletor_apartamento(f"e_{cpf}_{n}", (apto, bloco_apto))
    with st.form(f"form_edicao_{cpf}_{n}", border=False):
        c1, c2 = st.columns(2)
        nome_e = c1.text_input("Nome completo *", value=nome, max_chars=100, key=f"e_nome_{cpf}_{n}")
        email_e = c2.text_input("E-mail", value=email or "", max_chars=100, key=f"e_email_{cpf}_{n}")
        nasc_e = c1.date_input(
            "Data de nascimento *", value=nascimento, min_value=DATA_MINIMA,
            max_value=date.today(), format="DD/MM/YYYY", key=f"e_nasc_{cpf}_{n}",
        )
        sexo_e = c2.selectbox(
            "Sexo *", list(SEXOS), format_func=SEXOS.get,
            index=list(SEXOS).index(sexo) if sexo in SEXOS else 0, key=f"e_sexo_{cpf}_{n}",
        )

        st.markdown("**Telefones atuais** (marque para remover)")
        remover = []
        if not telefones:
            st.caption("Nenhum telefone cadastrado.")
        for telefone in telefones:
            if st.checkbox(val.formatar_telefone(telefone), key=f"e_rm_{cpf}_{telefone}_{n}"):
                remover.append(telefone)
        novo_txt = campo_telefone("Adicionar telefone", f"e_novo_{cpf}_{n}")

        nova_foto = st.file_uploader(
            "Trocar foto (PNG ou JPEG, até 2 MB)", type=TIPOS_FOTO, key=f"e_foto_{cpf}_{n}"
        )
        tirar_foto = st.checkbox(
            "Remover a foto atual", key=f"e_tirar_{cpf}_{n}", disabled=not foto_atual
        )
        b1, b2, _ = st.columns([1, 1, 4])
        salvar = b1.form_submit_button("Salvar alterações", type="primary")
        cancelar = b2.form_submit_button("Cancelar")

    if cancelar:
        abrir()
    if salvar:
        dados_foto = nova_foto.getvalue() if nova_foto else None
        novo_tel, erros_tel = val.montar_telefone(novo_txt)
        erros_tel = [f"Novo telefone: {p}" for p in erros_tel]
        ficam = [t for t in telefones if t not in remover]
        if novo_tel and novo_tel in ficam:
            erros_tel.append("Esse telefone já está cadastrado para o morador.")
        erros = (
            ([] if apto_e is not None else ["Escolha um apartamento."])
            + val.erros_nome(nome_e)
            + val.erros_email(email_e)
            + val.erros_data_nascimento(nasc_e)
            + erros_tel
            + val.erros_foto(dados_foto, LIMITE_FOTO)
        )
        if erros:
            mostrar_erros(erros)
            return
        try:
            repo.atualizar_morador(
                cpf, nome_e.strip(), email_e.strip(), sexo_e, nasc_e, apto_e[0], apto_e[1],
                dados_foto, tirar_foto, remover, [novo_tel] if novo_tel else [],
            )
        except psycopg2.Error as e:
            tratar_erro(e)
        else:
            st.session_state["n_edit_morador"] = n + 1
            concluir("Morador atualizado com sucesso.")


def cartao(m, telefones, foto):
    cpf, nome, email, _sexo, _nasc, apto, _tem_foto, idade, bloco_apto = m
    with st.container(border=True):
        if st.session_state["editando"] == cpf:
            formulario_edicao(m, telefones, foto)
            return

        c_foto, c_info, c_acoes = st.columns([1, 5, 1.6])
        with c_foto:
            if foto:
                mostrar_foto(foto, 90)
            else:
                st.markdown("### 👤")
        with c_info:
            st.markdown(f"**{nome}**")
            partes = [f"CPF {val.formatar_cpf(cpf)}"]
            if idade is not None:
                partes.append(f"{idade} anos")
            partes.append(f"Apto {apto}")
            local = locais_por_apto.get((apto, bloco_apto))
            if local:
                partes.append(local[2] or f"Bloco {local[1]}")
                partes.append(local[4])
            st.caption(" · ".join(partes))
            if email:
                st.caption(f"✉ {email}")
            if telefones:
                st.caption("📞 " + " · ".join(val.formatar_telefone(t) for t in telefones))
        with c_acoes:
            if st.button("Editar", key=f"btn_edit_{cpf}", icon=":material/edit:"):
                abrir(editando=cpf)
            if st.button("Excluir", key=f"btn_del_{cpf}", icon=":material/delete:"):
                abrir(excluindo=cpf)

        if st.session_state["excluindo"] == cpf:
            st.warning(
                f"Excluir {nome}? Os telefones e os veículos dele também serão apagados."
            )
            b1, b2, _ = st.columns([1, 1, 4])
            if b1.button("Sim, excluir", key=f"ok_del_{cpf}", type="primary"):
                try:
                    repo.excluir_morador(cpf)
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir("Morador excluído.")
            if b2.button("Cancelar", key=f"no_del_{cpf}"):
                abrir()


# pagina
st.title("Moradores e veículos")
m1, m2, m3 = st.columns(3)
m1.metric("Moradores", len(moradores))
m2.metric("Telefones cadastrados", sum(len(v) for v in telefones_por_cpf.values()))
m3.metric("Veículos", len(veiculos))

aba_morador, aba_veiculo = st.tabs(["Moradores", "Veículos"])

# aba moradores
with aba_morador:
    barra, botao = st.columns([5, 1.3])
    busca = barra.text_input(
        "Buscar", placeholder="Buscar por nome ou CPF", label_visibility="collapsed",
        key="busca_morador",
    )
    if botao.button("Novo morador", icon=":material/add:", type="primary"):
        abrir(novo=True)

    if st.session_state["novo_morador"]:
        formulario_novo()

    termo = busca.strip().lower()
    termo_digitos = val.somente_digitos(busca)
    filtrados = [
        m for m in moradores
        if not termo or termo in m[1].lower() or (termo_digitos and termo_digitos in m[0])
    ]

    if not moradores:
        st.info("Nenhum morador cadastrado ainda. Clique em “Novo morador”.")
    elif not filtrados:
        st.info("Nenhum morador encontrado para essa busca.")
    else:
        total_paginas = max(1, math.ceil(len(filtrados) / POR_PAGINA))
        if "pag_morador" in st.session_state:
            st.session_state["pag_morador"] = min(st.session_state["pag_morador"], total_paginas)
        pagina = 1
        if total_paginas > 1:
            pagina = st.number_input(
                f"Página (de {total_paginas})", min_value=1, max_value=total_paginas,
                value=1, step=1, key="pag_morador",
            )
        inicio = (pagina - 1) * POR_PAGINA
        visiveis = filtrados[inicio:inicio + POR_PAGINA]
        fotos = repo.buscar_fotos([m[0] for m in visiveis])
        for m in visiveis:
            cartao(m, telefones_por_cpf.get(m[0], []), fotos.get(m[0]))

# aba veiculos
with aba_veiculo:
    ano_max = date.today().year + 1
    donos = {f"{m[1]} ({val.formatar_cpf(m[0])})": m[0] for m in moradores}

    if veiculos:
        tabela = pd.DataFrame(
            [(v[0], v[1], v[2], v[3], v[5], val.formatar_cpf(v[4])) for v in veiculos],
            columns=["Placa", "Modelo", "Cor", "Ano", "Dono", "CPF do dono"],
        )
        st.dataframe(tabela, hide_index=True)
    else:
        st.info("Nenhum veículo cadastrado ainda.")

    with st.expander("Cadastrar veículo", expanded=not veiculos):
        if not donos:
            st.info("Cadastre um morador antes de cadastrar veículos.")
        else:
            kv = st.session_state.setdefault("n_cad_veiculo", 0)
            with st.form(f"form_novo_veiculo_{kv}", border=False):
                c1, c2 = st.columns(2)
                placa = c1.text_input("Placa *", placeholder="ABC1D23", key=f"v_placa_{kv}")
                dono = c2.selectbox("Dono *", list(donos), key=f"v_dono_{kv}")
                modelo = c1.text_input("Modelo *", max_chars=50, key=f"v_modelo_{kv}")
                cor = c2.text_input("Cor *", max_chars=30, key=f"v_cor_{kv}")
                ano = c1.number_input(
                    "Ano de fabricação *", min_value=1900, max_value=ano_max,
                    value=min(2020, ano_max), step=1, key=f"v_ano_{kv}",
                )
                enviar_v = st.form_submit_button("Salvar veículo", type="primary")
            if enviar_v:
                erros = (
                    val.erros_placa(placa)
                    + val.erros_texto(modelo, "o modelo", maximo=50)
                    + val.erros_texto(cor, "a cor", maximo=30)
                    + val.erros_ano_veiculo(ano)
                )
                if erros:
                    mostrar_erros(erros)
                else:
                    try:
                        repo.inserir_veiculo(
                            val.normalizar_placa(placa), donos[dono], modelo.strip(),
                            cor.strip(), int(ano),
                        )
                    except psycopg2.Error as e:
                        tratar_erro(e)
                    else:
                        st.session_state["n_cad_veiculo"] = kv + 1
                        concluir("Veículo cadastrado com sucesso.")

    if veiculos:
        with st.expander("Editar ou excluir veículo"):
            opcoes_v = {f"{v[0]} - {v[1] or 'sem modelo'}": v for v in veiculos}
            escolhido_v = st.selectbox("Escolha o veículo", list(opcoes_v), key="v_escolhido")
            v = opcoes_v[escolhido_v]
            placa_sel = v[0]
            lista_donos = list(donos)
            indice_dono = next((i for i, r in enumerate(lista_donos) if donos[r] == v[4]), 0)

            with st.form(f"form_editar_veiculo_{placa_sel}", border=False):
                c1, c2 = st.columns(2)
                dono_e = c1.selectbox("Dono *", lista_donos, index=indice_dono, key=f"ve_dono_{placa_sel}")
                modelo_e = c2.text_input("Modelo *", value=v[1] or "", max_chars=50, key=f"ve_modelo_{placa_sel}")
                cor_e = c1.text_input("Cor *", value=v[2] or "", max_chars=30, key=f"ve_cor_{placa_sel}")
                ano_e = c2.number_input(
                    "Ano de fabricação *", min_value=1900, max_value=ano_max,
                    value=min(max(int(v[3] or 2020), 1900), ano_max), step=1,
                    key=f"ve_ano_{placa_sel}",
                )
                salvar_v = st.form_submit_button("Salvar alterações", type="primary")
            if salvar_v:
                erros = (
                    val.erros_texto(modelo_e, "o modelo", maximo=50)
                    + val.erros_texto(cor_e, "a cor", maximo=30)
                    + val.erros_ano_veiculo(ano_e)
                )
                if erros:
                    mostrar_erros(erros)
                else:
                    try:
                        repo.atualizar_veiculo(
                            placa_sel, donos[dono_e], modelo_e.strip(), cor_e.strip(), int(ano_e)
                        )
                    except psycopg2.Error as e:
                        tratar_erro(e)
                    else:
                        concluir("Veículo atualizado com sucesso.")

            confirmar_v = st.checkbox(
                f"Confirmo a exclusão do veículo {placa_sel}", key=f"conf_del_v_{placa_sel}"
            )
            if st.button("Excluir veículo", disabled=not confirmar_v, key="btn_del_veiculo"):
                try:
                    repo.excluir_veiculo(placa_sel)
                except psycopg2.Error as e:
                    tratar_erro(e)
                else:
                    concluir("Veículo excluído.")