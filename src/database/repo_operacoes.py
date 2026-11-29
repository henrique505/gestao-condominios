"""camada de persistência para as operações diárias do condomínio:
- reservas de áreas comuns(aciona a Trigger atualiza_ocupacao_area)
- cadastro de visitantes
- registro de visitas/controle de portaria(aciona a Procedure registrar_saida_visita)"""
from database.connection import get_connection



# funções auxiliares

def _executar_consulta(comando_sql, parametros=None):
    # executa comandos SELECT e retorna todas as linhas encontradas
    conexao = get_connection()
    try:
        with conexao.cursor() as cursor:
            cursor.execute(comando_sql, parametros)
            return cursor.fetchall()
    finally:
        conexao.close()


def _executar_alteracao(comando_sql, parametros=None):
    # executa INSERT, UPDATE, DELETE ou CALL dentro de uma transação segura
    conexao = get_connection()
    try:
        with conexao:
            with conexao.cursor() as cursor:
                cursor.execute(comando_sql, parametros)
    finally:
        conexao.close()



# consultas auxiliares


def listar_moradores_com_condominio():
    """retorna os moradores junto com o apartamento, bloco e condomínio onde moram.
    permite filtrar na tela para que um morador reserve apenas áreas do seu condomínio.
    colunas:(cpf, nome_morador, num_apartamento, idbloco, nome_bloco, cnpj_cond, nome_cond)"""
    sql = """
        SELECT m.cpf,
               m.nome AS nome_morador,
               m.idapartamento,
               m.idbloco,
               b.nome AS nome_bloco,
               c.cnpj AS cnpj_cond,
               c.nome AS nome_cond
        FROM morador m
        JOIN apartamento a ON a.num_apartamento = m.idapartamento AND a.idbloco = m.idbloco
        JOIN bloco b ON b.cod_bloco = a.idbloco
        JOIN condominio c ON c.cnpj = b.idcondominio
        ORDER BY c.nome, m.nome
    """
    return _executar_consulta(sql)


def listar_areas_comuns_disponiveis():
    """retorna todas as áreas comuns com o nome e CNPJ do condomínio.
    colunas:(cod_area_comum, nome_area, capacidade, valor_taxa, ocupado, cnpj_cond, nome_cond)"""
    sql = """
        SELECT ac.cod_area_comum,
               ac.nome AS nome_area,
               ac.capacidade,
               ac.valor_taxa_de_uso,
               ac.ocupado,
               c.cnpj AS cnpj_cond,
               c.nome AS nome_cond
        FROM area_comum ac
        JOIN condominio c ON c.cnpj = ac.idcondominio
        ORDER BY c.nome, ac.nome
    """
    return _executar_consulta(sql)


def listar_apartamentos_para_visita():
    """retorna todos os apartamentos com bloco e condomínio para o controle de portaria.
    colunas:(num_apartamento, idbloco, nome_bloco, cnpj_cond, nome_cond)"""
    sql = """
        SELECT a.num_apartamento,
               a.idbloco,
               b.nome AS nome_bloco,
               c.cnpj AS cnpj_cond,
               c.nome AS nome_cond
        FROM apartamento a
        JOIN bloco b ON b.cod_bloco = a.idbloco
        JOIN condominio c ON c.cnpj = b.idcondominio
        ORDER BY c.nome, b.nome, a.num_apartamento
    """
    return _executar_consulta(sql)



# CRUD reservas(Trigger atualiza_ocupacao_area)

def listar_reservas():
    """retorna todas as reservas cruzando morador, área comum e condomínio.
    colunas:(cpf, nome_morador, cod_area_comum, nome_area, area_ocupada,
              nome_condominio, data_hora, data_hora_fim, data_pedido)"""
    sql = """
        SELECT r.cpf,
               m.nome AS nome_morador,
               r.cod_area_comum,
               ac.nome AS nome_area,
               ac.ocupado AS area_ocupada,
               c.nome AS nome_condominio,
               r.data_hora,
               r.data_hora_fim,
               r.data_pedido
        FROM reserva r
        JOIN morador m ON m.cpf = r.cpf
        JOIN area_comum ac ON ac.cod_area_comum = r.cod_area_comum
        JOIN condominio c ON c.cnpj = ac.idcondominio
        ORDER BY r.data_hora DESC
    """
    return _executar_consulta(sql)


def listar_reservas_area_na_data(cod_area_comum, data_reserva):
    """retorna os intervalos (início e fim) e nomes dos moradores que já reservaram
    a área comum na data escolhida, permitindo avisar na tela em tempo real.
    colunas:(data_hora, data_hora_fim, nome_morador)"""
    sql = """
        SELECT r.data_hora, r.data_hora_fim, m.nome
        FROM reserva r
        JOIN morador m ON m.cpf = r.cpf
        WHERE r.cod_area_comum = %s
          AND DATE(r.data_hora) = %s
        ORDER BY r.data_hora
    """
    return _executar_consulta(sql, (cod_area_comum, data_reserva))


def existe_conflito_horario_reserva(
    cod_area_comum,
    data_hora_inicio,
    data_hora_fim,
    ignorar_cpf=None,
    ignorar_data_hora_inicio=None,
):
    """verifica se existe sobreposição de horário para a área comum desejada.
    dois intervalos [inicio1, fim1) e [inicio2, fim2) colidem quando:
    inicio1 < fim2 AND fim1 > inicio2
    quando ignorar_cpf e ignorar_data_hora_inicio são informados (na edição),
    desconsidera a própria reserva que está sendo editada"""
    if ignorar_cpf is not None and ignorar_data_hora_inicio is not None:
        sql = """
            SELECT 1 FROM reserva
            WHERE cod_area_comum = %s
              AND data_hora < %s
              AND data_hora_fim > %s
              AND NOT (cpf = %s AND data_hora = %s)
        """
        parametros = (
            cod_area_comum,
            data_hora_fim,
            data_hora_inicio,
            ignorar_cpf,
            ignorar_data_hora_inicio,
        )
    else:
        sql = """
            SELECT 1 FROM reserva
            WHERE cod_area_comum = %s
              AND data_hora < %s
              AND data_hora_fim > %s
        """
        parametros = (cod_area_comum, data_hora_fim, data_hora_inicio)

    return len(_executar_consulta(sql, parametros)) > 0


def inserir_reserva(cpf_morador, cod_area_comum, data_hora_inicio, data_hora_fim, data_pedido):
    """grava uma nova reserva com horário de início e fim. ao inserir, o PostgreSQL
    dispara automaticamente a Trigger 'atualiza_ocupacao_area'"""
    sql = """
        INSERT INTO reserva (cpf, cod_area_comum, data_hora, data_hora_fim, data_pedido)
        VALUES (%s, %s, %s, %s, %s)
    """
    _executar_alteracao(sql, (cpf_morador, cod_area_comum, data_hora_inicio, data_hora_fim, data_pedido))


def atualizar_reserva(
    cpf_morador,
    cod_area_comum,
    data_hora_inicio_original,
    nova_data_hora_inicio,
    nova_data_hora_fim,
    nova_data_pedido,
):
    # atualiza a data, horário de início, horário de término e data do pedido de uma reserva
    sql = """
        UPDATE reserva
        SET data_hora = %s,
            data_hora_fim = %s,
            data_pedido = %s
        WHERE cpf = %s
          AND cod_area_comum = %s
          AND data_hora = %s
    """
    _executar_alteracao(
        sql,
        (
            nova_data_hora_inicio,
            nova_data_hora_fim,
            nova_data_pedido,
            cpf_morador,
            cod_area_comum,
            data_hora_inicio_original,
        ),
    )


def excluir_reserva(cpf_morador, cod_area_comum, data_hora_reserva):
    """cancela/exclui uma reserva. a Trigger no banco verifica se restaram outras
    reservas para a área e atualiza 'Ocupado' para FALSE caso esteja livre"""
    sql = """
        DELETE FROM reserva
        WHERE cpf = %s AND cod_area_comum = %s AND data_hora = %s
    """
    _executar_alteracao(sql, (cpf_morador, cod_area_comum, data_hora_reserva))


# CRUD visitantes


def listar_visitantes():
    """retorna todos os visitantes cadastrados ordenados pelo nome.
    colunas:(cpf, nome_completo)"""
    sql = "SELECT cpf, nome_completo FROM visitante ORDER BY nome_completo"
    return _executar_consulta(sql)


def inserir_visitante(cpf, nome_completo):
    # cadastra um novo visitante no sistema
    sql = "INSERT INTO visitante (cpf, nome_completo) VALUES (%s, %s)"
    _executar_alteracao(sql, (cpf, nome_completo))


def atualizar_visitante(cpf, novo_nome_completo):
    # atualiza o nome de um visitante(o CPF é chave primária e não muda)
    sql = "UPDATE visitante SET nome_completo = %s WHERE cpf = %s"
    _executar_alteracao(sql, (novo_nome_completo, cpf))


def excluir_visitante(cpf):
    # remove um visitante. bloqueado pelo banco se houver visitas registradas no histórico
    sql = "DELETE FROM visitante WHERE cpf = %s"
    _executar_alteracao(sql, (cpf,))


# CRUD visitas/portaria(Procedure registrar_saida_visita)


def listar_visitas():
    """retorna o histórico completo de visitas com nomes do visitante, bloco e condomínio.
    colunas:(num_apartamento, idbloco, nome_bloco, nome_condominio,
              cpf, nome_visitante, data_hora_entrada, data_hora_saida)"""
    sql = """
        SELECT v.num_apartamento,
               v.idbloco,
               b.nome AS nome_bloco,
               c.nome AS nome_condominio,
               v.cpf,
               vis.nome_completo AS nome_visitante,
               v.data_hora_entrada,
               v.data_hora_saida
        FROM visita v
        JOIN visitante vis ON vis.cpf = v.cpf
        JOIN apartamento a ON a.num_apartamento = v.num_apartamento AND a.idbloco = v.idbloco
        JOIN bloco b ON b.cod_bloco = a.idbloco
        JOIN condominio c ON c.cnpj = b.idcondominio
        ORDER BY v.data_hora_entrada DESC
    """
    return _executar_consulta(sql)


def inserir_visita(num_apartamento, id_bloco, cpf_visitante, data_hora_entrada, data_hora_saida=None):
    # registra a entrada de um visitante em um apartamento
    sql = """
        INSERT INTO visita (num_apartamento, idbloco, cpf, data_hora_entrada, data_hora_saida)
        VALUES (%s, %s, %s, %s, %s)
    """
    _executar_alteracao(sql, (num_apartamento, id_bloco, cpf_visitante, data_hora_entrada, data_hora_saida))


def registrar_saida_visita_via_procedure(num_apartamento, id_bloco, cpf_visitante, data_hora_entrada):
    """aciona a Procedure 'registrar_saida_visita' diretamente no PostgreSQL
    para registrar a data e hora atual como saída do visitante"""
    sql = "CALL registrar_saida_visita(%s, %s, %s, %s)"
    _executar_alteracao(sql, (num_apartamento, id_bloco, cpf_visitante, data_hora_entrada))


def atualizar_saida_manual_visita(num_apartamento, id_bloco, cpf_visitante, data_hora_entrada, nova_data_hora_saida):
    # permite corrigir manualmente a data/hora de saída de uma visita
    sql = """
        UPDATE visita
        SET data_hora_saida = %s
        WHERE num_apartamento = %s
          AND idbloco = %s
          AND cpf = %s
          AND data_hora_entrada = %s
    """
    _executar_alteracao(sql, (nova_data_hora_saida, num_apartamento, id_bloco, cpf_visitante, data_hora_entrada))


def excluir_visita(num_apartamento, id_bloco, cpf_visitante, data_hora_entrada):
    # remove um registro de visita pela sua chave primária composta de 4 colunas
    sql = """
        DELETE FROM visita
        WHERE num_apartamento = %s
          AND idbloco = %s
          AND cpf = %s
          AND data_hora_entrada = %s
    """
    _executar_alteracao(sql, (num_apartamento, id_bloco, cpf_visitante, data_hora_entrada))
