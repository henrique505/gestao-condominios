"""camada de persistencia de RH: funcionarios, cargos e a ligacao tem

tem e a tabela que liga funcionario a cargo, chave (matricula, num_identificador)
os relatorios vem das views do banco (02_views_procs_triggers.sql)
"""
from database.connection import get_connection


# funcoes auxiliares
def _consultar(sql, params=None):
    """executa um select e devolve todas as linhas"""
    con = get_connection()
    try:
        with con.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        con.close()


def _executar(*comandos):
    """executa varios comandos na mesma transacao, se um falhar nenhum vale
    cada comando e uma tupla 
    """
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                for sql, params in comandos:
                    cur.execute(sql, params)
    finally:
        con.close()


# opcoes para listas de escolha
def listar_condominios():
    """colunas: cnpj, nome"""
    return _consultar("SELECT cnpj, nome FROM condominio ORDER BY nome")


# cargo
def listar_cargos():
    """cargos com quantos funcionarios tem cada um

    colunas: num_identificador, descricao, salario_base, qtd_funcionarios
    """
    return _consultar(
        """SELECT c.num_identificador, c.descricao, c.salario_base,
                  COUNT(t.matricula) AS qtd_funcionarios
           FROM cargo c
           LEFT JOIN tem t ON t.num_identificador = c.num_identificador
           GROUP BY c.num_identificador, c.descricao, c.salario_base
           ORDER BY c.descricao"""
    )


def existe_cargo_com_descricao(descricao, ignorar_id=None):
    """evita dois cargos com o mesmo nome, sem diferenciar maiusculas"""
    linhas = _consultar(
        """SELECT 1 FROM cargo
           WHERE LOWER(TRIM(descricao)) = LOWER(TRIM(%s))
             AND (%s::int IS NULL OR num_identificador <> %s::int)""",
        (descricao, ignorar_id, ignorar_id),
    )
    return len(linhas) > 0


def inserir_cargo(descricao, salario_base):
    """o numero identificador e gerado aqui (maior + 1), devolve o numero criado"""
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                cur.execute(
                    """INSERT INTO cargo (num_identificador, descricao, salario_base)
                       SELECT COALESCE(MAX(num_identificador), 0) + 1, %s, %s FROM cargo
                       RETURNING num_identificador""",
                    (descricao, salario_base),
                )
                return cur.fetchone()[0]
    finally:
        con.close()


def atualizar_cargo(num_identificador, descricao, salario_base):
    _executar((
        "UPDATE cargo SET descricao = %s, salario_base = %s WHERE num_identificador = %s",
        (descricao, salario_base, num_identificador),
    ))


def excluir_cargo(num_identificador):
    """falha com ForeignKeyViolation se ainda tem funcionario com esse cargo"""
    _executar(("DELETE FROM cargo WHERE num_identificador = %s", (num_identificador,)))


# funcionario
def listar_funcionarios():
    """funcionarios com o condominio e os cargos juntos num texto

    colunas: matricula, nome, data_contratacao, cnpj, condominio, cargos
    """
    return _consultar(
        """SELECT f.matricula, f.nome, f.data_contratacao, f.idcondominio, c.nome,
                  COALESCE(STRING_AGG(ca.descricao, ', ' ORDER BY ca.descricao), '') AS cargos
           FROM funcionario f
           JOIN condominio c ON c.cnpj = f.idcondominio
           LEFT JOIN tem t ON t.matricula = f.matricula
           LEFT JOIN cargo ca ON ca.num_identificador = t.num_identificador
           GROUP BY f.matricula, f.nome, f.data_contratacao, f.idcondominio, c.nome
           ORDER BY f.nome"""
    )


def inserir_funcionario(cnpj, nome, data_contratacao, num_cargo=None):
    """cria o funcionario (matricula = maior + 1) e, se veio cargo, a ligacao tem
    tudo na mesma transacao, devolve a matricula criada
    """
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                cur.execute(
                    """INSERT INTO funcionario (matricula, idcondominio, nome, data_contratacao)
                       SELECT COALESCE(MAX(matricula), 0) + 1, %s, %s, %s FROM funcionario
                       RETURNING matricula""",
                    (cnpj, nome, data_contratacao),
                )
                matricula = cur.fetchone()[0]
                if num_cargo is not None:
                    cur.execute(
                        "INSERT INTO tem (matricula, num_identificador) VALUES (%s, %s)",
                        (matricula, num_cargo),
                    )
                return matricula
    finally:
        con.close()


def atualizar_funcionario(matricula, cnpj, nome, data_contratacao):
    _executar((
        """UPDATE funcionario
           SET idcondominio = %s, nome = %s, data_contratacao = %s
           WHERE matricula = %s""",
        (cnpj, nome, data_contratacao, matricula),
    ))


def excluir_funcionario(matricula):
    """apaga primeiro as ligacoes tem e depois o funcionario, na mesma transacao"""
    _executar(
        ("DELETE FROM tem WHERE matricula = %s", (matricula,)),
        ("DELETE FROM funcionario WHERE matricula = %s", (matricula,)),
    )


# tem (funcionario x cargo)
def listar_tem():
    """colunas: matricula, funcionario, num_identificador, cargo, salario_base"""
    return _consultar(
        """SELECT t.matricula, f.nome, t.num_identificador, ca.descricao, ca.salario_base
           FROM tem t
           JOIN funcionario f ON f.matricula = t.matricula
           JOIN cargo ca ON ca.num_identificador = t.num_identificador
           ORDER BY f.nome, ca.descricao"""
    )


def inserir_tem(matricula, num_identificador):
    """falha com UniqueViolation se o funcionario ja tem esse cargo"""
    _executar((
        "INSERT INTO tem (matricula, num_identificador) VALUES (%s, %s)",
        (matricula, num_identificador),
    ))


def atualizar_tem(matricula, cargo_antigo, cargo_novo):
    """troca o cargo da ligacao, ex promocao"""
    _executar((
        """UPDATE tem SET num_identificador = %s
           WHERE matricula = %s AND num_identificador = %s""",
        (cargo_novo, matricula, cargo_antigo),
    ))


def excluir_tem(matricula, num_identificador):
    _executar((
        "DELETE FROM tem WHERE matricula = %s AND num_identificador = %s",
        (matricula, num_identificador),
    ))


# views (relatorios)
def relatorio_funcionarios():
    """view vw_relatorio_funcionarios
    colunas: matricula, funcionario, condominio, data_contratacao, cargo, salario_base
    """
    return _consultar("SELECT * FROM vw_relatorio_funcionarios ORDER BY funcionario, cargo")


def relatorio_moradores():
    """view vw_relatorio_moradores
    colunas: cpf, morador, email, data_nascimento, idade, condominio, bloco,
             num_apartamento, andar, quartos, qtd_telefones, qtd_veiculos
    """
    return _consultar("SELECT * FROM vw_relatorio_moradores ORDER BY condominio, bloco, num_apartamento, morador")


def folha_por_condominio():
    """view vw_folha_por_condominio
    colunas: cnpj, condominio, qtd_funcionarios, folha_base_total
    """
    return _consultar("SELECT * FROM vw_folha_por_condominio ORDER BY condominio")