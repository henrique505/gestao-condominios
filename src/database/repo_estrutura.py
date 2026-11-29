"""Camada de persistência (acesso ao banco) para a estrutura física:
Condomínio, Bloco, Apartamento e Área Comum.

Todas as funções aqui falam diretamente com o PostgreSQL usando queries
parametrizadas (%s) para evitar SQL Injection e garantir integridade.
"""
from database.connection import get_connection


# funcoes auxiliares pra acessar o banco

def _executar_consulta(comando_sql, parametros=None):
    # executa comandos SELECT e retorna todas as linhas encontradas da ultima consulta
    conexao = get_connection()
    try:
        with conexao.cursor() as cursor:
            cursor.execute(comando_sql, parametros)
            return cursor.fetchall()
    finally:
        conexao.close()


def _executar_alteracao(comando_sql, parametros=None):
    # executa INSERT, UPDATE ou DELETE se ocorrer qualquer erro, o 'with conexao:' desfaz (rollback) automaticamente
    conexao = get_connection()
    try:
        with conexao:
            with conexao.cursor() as cursor:
                cursor.execute(comando_sql, parametros)
    finally:
        conexao.close()


# crud condominio
def listar_condominios():
    # retorna todos os condomínios cadastrados ordenados pelo nome

    sql = """
        SELECT cnpj, nome, data_de_inauguracao, cidade, bairro, estado
        FROM condominio
        ORDER BY nome
    """
    return _executar_consulta(sql)


def inserir_condominio(cnpj, nome, data_inauguracao, cidade, bairro, estado):
    # insere um novo condomínio no banco de dados
    sql = """
        INSERT INTO condominio (cnpj, nome, data_de_inauguracao, cidade, bairro, estado)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    _executar_alteracao(sql, (cnpj, nome, data_inauguracao, cidade, bairro, estado))


def atualizar_condominio(cnpj, nome, data_inauguracao, cidade, bairro, estado):
    # atualiza os dados cadastrais de um condomínio existente
    sql = """
        UPDATE condominio
        SET nome = %s,
            data_de_inauguracao = %s,
            cidade = %s,
            bairro = %s,
            estado = %s
        WHERE cnpj = %s
    """
    _executar_alteracao(sql, (nome, data_inauguracao, cidade, bairro, estado, cnpj))


def excluir_condominio(cnpj):
    # remove um condomínio pelo CNPJ
    # falhará com ForeignKeyViolation se ainda existirem blocos, áreas comuns ou funcionários vinculados a ele

    sql = "DELETE FROM condominio WHERE cnpj = %s"
    _executar_alteracao(sql, (cnpj,))


# crud do bloco
def listar_blocos():
    # retorna todos os blocos junto com o nome do condomínio ao qual pertencem

    sql = """
        SELECT b.cod_bloco,
               b.idcondominio,
               c.nome AS nome_condominio,
               b.nome AS nome_bloco,
               b.qtd_andares,
               b.ano_construcao
        FROM bloco b
        JOIN condominio c ON c.cnpj = b.idcondominio
        ORDER BY c.nome, b.nome
    """
    return _executar_consulta(sql)

def existe_bloco_com_mesmo_nome(cnpj_condominio, nome_bloco, ignorar_cod_bloco=None):
    # verifica se já existe um bloco com o mesmo nome (ignorando maiúsculas/minúsculas) dentro do mesmo condomínio, evitando duplicidade lógica

    if ignorar_cod_bloco is not None:
        sql = """
            SELECT 1 FROM bloco
            WHERE idcondominio = %s
              AND LOWER(TRIM(nome)) = LOWER(TRIM(%s))
              AND cod_bloco <> %s
        """
        resultado = _executar_consulta(sql, (cnpj_condominio, nome_bloco, ignorar_cod_bloco))
    else:
        sql = """
            SELECT 1 FROM bloco
            WHERE idcondominio = %s
              AND LOWER(TRIM(nome)) = LOWER(TRIM(%s))
        """
        resultado = _executar_consulta(sql, (cnpj_condominio, nome_bloco))
    return len(resultado) > 0


def obter_maior_andar_ocupado_no_bloco(cod_bloco):
    # retorna o maior andar entre os apartamentos já cadastrados naquele bloco. Usado para impedir que alguém reduza 'qtd_andares' do bloco abaixo de um andar que já possui apartamentos cadastrados

    sql = """
        SELECT COALESCE(MAX(andar_apartamento), 0)
        FROM apartamento
        WHERE idbloco = %s
    """
    resultado = _executar_consulta(sql, (cod_bloco,))
    return resultado[0][0] if resultado else 0

def inserir_bloco(cnpj_condominio, nome_bloco, qtd_andares, ano_construcao):
    # insere um novo bloco
    sql = """
        INSERT INTO bloco (idcondominio, nome, qtd_andares, ano_construcao)
        VALUES (%s, %s, %s, %s)
    """
    _executar_alteracao(sql, (cnpj_condominio, nome_bloco, qtd_andares, ano_construcao))


def atualizar_bloco(cod_bloco, cnpj_condominio, nome_bloco, qtd_andares, ano_construcao):
    # atualiza os dados de um bloco específico identificado por cod_bloco
    sql = """
        UPDATE bloco
        SET idcondominio = %s,
            nome = %s,
            qtd_andares = %s,
            ano_construcao = %s
        WHERE cod_bloco = %s
    """
    _executar_alteracao(sql, (cnpj_condominio, nome_bloco, qtd_andares, ano_construcao, cod_bloco))


def excluir_bloco(cod_bloco):
    # exclui um bloco pelo código. Bloqueado pelo banco se houver apartamentos nele
    sql = "DELETE FROM bloco WHERE cod_bloco = %s"
    _executar_alteracao(sql, (cod_bloco,))


# crud de apartamento
def listar_apartamentos():
    """ retorna todos os apartamentos com o nome do bloco e do condomínio.
    Colunas: (num_apartamento, idbloco, nome_bloco, cnpj_condominio, nome_condominio,
              andar_apartamento, qtd_vagas, qtd_quartos, qtd_banheiro)
    """
    sql = """
        SELECT a.num_apartamento,
               a.idbloco,
               b.nome AS nome_bloco,
               c.cnpj AS cnpj_condominio,
               c.nome AS nome_condominio,
               a.andar_apartamento,
               a.qtd_vagas,
               a.qtd_quartos,
               a.qtd_banheiro
        FROM apartamento a
        JOIN bloco b ON b.cod_bloco = a.idbloco
        JOIN condominio c ON c.cnpj = b.idcondominio
        ORDER BY c.nome, b.nome, a.num_apartamento
    """
    return _executar_consulta(sql)


def inserir_apartamento(num_apartamento, cod_bloco, andar, qtd_vagas, qtd_quartos, qtd_banheiros):
    # cadastra um apartamento dentro de um bloco específico
    sql = """
        INSERT INTO apartamento (
            num_apartamento, idbloco, andar_apartamento,
            qtd_vagas, qtd_quartos, qtd_banheiro
        )
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    _executar_alteracao(
        sql, (num_apartamento, cod_bloco, andar, qtd_vagas, qtd_quartos, qtd_banheiros)
    )


def atualizar_apartamento(num_apartamento, cod_bloco, andar, qtd_vagas, qtd_quartos, qtd_banheiros):
    sql = """
        UPDATE apartamento
        SET andar_apartamento = %s,
            qtd_vagas = %s,
            qtd_quartos = %s,
            qtd_banheiro = %s
        WHERE num_apartamento = %s AND idbloco = %s
    """
    _executar_alteracao(
        sql, (andar, qtd_vagas, qtd_quartos, qtd_banheiros, num_apartamento, cod_bloco)
    )


def excluir_apartamento(num_apartamento, cod_bloco):
    # exclui um apartamento usando a chave composta (número + código do bloco)
    sql = "DELETE FROM apartamento WHERE num_apartamento = %s AND idbloco = %s"
    _executar_alteracao(sql, (num_apartamento, cod_bloco))


# crud area comum
def listar_areas_comuns():
    """ retorna todas as áreas comuns junto com o nome do condomínio.
    Colunas: (cod_area_comum, idcondominio, nome_condominio, nome_area,
              capacidade, valor_taxa_de_uso, ocupado)
    """
    sql = """
        SELECT ac.cod_area_comum,
               ac.idcondominio,
               c.nome AS nome_condominio,
               ac.nome AS nome_area,
               ac.capacidade,
               ac.valor_taxa_de_uso,
               ac.ocupado
        FROM area_comum ac
        JOIN condominio c ON c.cnpj = ac.idcondominio
        ORDER BY c.nome, ac.nome
    """
    return _executar_consulta(sql)

def existe_area_com_mesmo_nome(cnpj_condominio, nome_area, ignorar_cod_area=None):
    # verifica se já existe uma área comum com o mesmo nome no mesmo condomínio
    if ignorar_cod_area is not None:
        sql = """
            SELECT 1 FROM area_comum
            WHERE idcondominio = %s
              AND LOWER(TRIM(nome)) = LOWER(TRIM(%s))
              AND cod_area_comum <> %s
        """
        resultado = _executar_consulta(sql, (cnpj_condominio, nome_area, ignorar_cod_area))
    else:
        sql = """
            SELECT 1 FROM area_comum
            WHERE idcondominio = %s
              AND LOWER(TRIM(nome)) = LOWER(TRIM(%s))
        """
        resultado = _executar_consulta(sql, (cnpj_condominio, nome_area))
    return len(resultado) > 0

def inserir_area_comum(cnpj_condominio, nome_area, capacidade, valor_taxa, ocupado=False):
    sql = """
        INSERT INTO area_comum (idcondominio, nome, capacidade, valor_taxa_de_uso, ocupado)
        VALUES (%s, %s, %s, %s, %s)
    """
    _executar_alteracao(sql, (cnpj_condominio, nome_area, capacidade, valor_taxa, ocupado))


def atualizar_area_comum(cod_area_comum, cnpj_condominio, nome_area, capacidade, valor_taxa, ocupado):
    # atualiza os dados de uma área comum existente
    sql = """
        UPDATE area_comum
        SET idcondominio = %s,
            nome = %s,
            capacidade = %s,
            valor_taxa_de_uso = %s,
            ocupado = %s
        WHERE cod_area_comum = %s
    """
    _executar_alteracao(
        sql, (cnpj_condominio, nome_area, capacidade, valor_taxa, ocupado, cod_area_comum)
    )


def excluir_area_comum(cod_area_comum):
    # exclui uma área comum. Bloqueado pelo banco se houver reservas vinculadas
    sql = "DELETE FROM area_comum WHERE cod_area_comum = %s"
    _executar_alteracao(sql, (cod_area_comum,))