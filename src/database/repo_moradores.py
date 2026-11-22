"""camada de persistencia de moradores, telefones e veiculos

cpf e telefone chegam so com digitos
"""
import psycopg2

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


def _executar(sql, params=None):
    """executa insert, update ou delete com commit, ou rollback se der erro"""
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                cur.execute(sql, params)
    finally:
        con.close()


# opcoes para listas de escolha
def listar_locais_apartamentos():
    """apartamentos com bloco e condominio, usado nos seletores em cascata

    colunas: num_apartamento, cod_bloco, nome_bloco, cnpj, nome_condominio
    """
    return _consultar(
        """SELECT a.num_apartamento, b.cod_bloco, b.nome, c.cnpj, c.nome
           FROM apartamento a
           JOIN bloco b ON b.cod_bloco = a.idbloco
           JOIN condominio c ON c.cnpj = b.idcondominio
           ORDER BY c.nome, b.nome, a.num_apartamento"""
    )


# morador
def listar_moradores():
    """moradores sem os bytes da foto, so diz se tem foto

    a idade e derivada, nao fica no banco e e calculada pela data de nascimento
    colunas: cpf, nome, email, sexo, data_nascimento, apartamento, tem_foto, idade, bloco
    """
    return _consultar(
        """SELECT cpf, nome, email, sexo, data_de_nascimento, idapartamento,
                  (foto IS NOT NULL) AS tem_foto,
                  EXTRACT(YEAR FROM AGE(data_de_nascimento))::int AS idade,
                  idbloco
           FROM morador
           ORDER BY nome"""
    )


def listar_telefones_por_morador():
    """dicionario {cpf: [telefones]} com todos de uma vez"""
    resultado = {}
    for cpf, numero in _consultar(
        "SELECT idmorador, num_telefone FROM telefone ORDER BY idmorador, num_telefone"
    ):
        resultado.setdefault(cpf, []).append(numero.strip())
    return resultado


def buscar_fotos(cpfs):
    """dicionario {cpf: bytes} so com as fotos dos cpfs pedidos"""
    if not cpfs:
        return {}
    linhas = _consultar(
        "SELECT cpf, foto FROM morador WHERE cpf = ANY(%s) AND foto IS NOT NULL",
        (list(cpfs),),
    )
    return {cpf: bytes(foto) for cpf, foto in linhas}  # o postgresql devolve memoryview


def inserir_morador(cpf, nome, email, sexo, data_nascimento, id_apartamento, id_bloco,
                    foto=None, telefones=None):
    """cadastra o morador e os telefones na mesma transacao

    se algo falhar nada e gravado
    """
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                cur.execute(
                    """INSERT INTO morador
                           (cpf, nome, email, sexo, data_de_nascimento, idapartamento, idbloco, foto)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    (cpf, nome, email or None, sexo, data_nascimento, id_apartamento,
                     id_bloco, psycopg2.Binary(foto) if foto else None),
                )
                for numero in dict.fromkeys(telefones or []):  # tira repetidos
                    cur.execute(
                        "INSERT INTO telefone (idmorador, num_telefone) VALUES (%s, %s)",
                        (cpf, numero),
                    )
    finally:
        con.close()


def atualizar_morador(cpf, nome, email, sexo, data_nascimento, id_apartamento, id_bloco,
                      foto=None, remover_foto=False,
                      telefones_remover=None, telefones_novos=None):
    """atualiza o morador e os telefones na mesma transacao

    sem foto nova a foto atual e mantida
    """
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                if remover_foto:
                    cur.execute(
                        """UPDATE morador
                           SET nome = %s, email = %s, sexo = %s, data_de_nascimento = %s,
                               idapartamento = %s, idbloco = %s, foto = NULL
                           WHERE cpf = %s""",
                        (nome, email or None, sexo, data_nascimento, id_apartamento,
                         id_bloco, cpf),
                    )
                else:
                    cur.execute(
                        """UPDATE morador
                           SET nome = %s, email = %s, sexo = %s, data_de_nascimento = %s,
                               idapartamento = %s, idbloco = %s, foto = COALESCE(%s, foto)
                           WHERE cpf = %s""",
                        (nome, email or None, sexo, data_nascimento, id_apartamento,
                         id_bloco, psycopg2.Binary(foto) if foto else None, cpf),
                    )
                for numero in telefones_remover or []:
                    cur.execute(
                        "DELETE FROM telefone WHERE idmorador = %s AND num_telefone = %s",
                        (cpf, numero),
                    )
                for numero in telefones_novos or []:
                    cur.execute(
                        "INSERT INTO telefone (idmorador, num_telefone) VALUES (%s, %s)",
                        (cpf, numero),
                    )
    finally:
        con.close()


def excluir_morador(cpf):
    """apaga o morador junto com telefones e veiculos na mesma transacao

    se ele tiver reserva o banco recusa e nada e apagado
    """
    con = get_connection()
    try:
        with con:
            with con.cursor() as cur:
                cur.execute("DELETE FROM telefone WHERE idmorador = %s", (cpf,))
                cur.execute("DELETE FROM veiculo WHERE idmorador = %s", (cpf,))
                cur.execute("DELETE FROM morador WHERE cpf = %s", (cpf,))
    finally:
        con.close()


# veiculo
def listar_veiculos():
    """veiculos com o nome do dono (join com morador)

    colunas: placa, modelo, cor, ano, cpf_dono, nome_dono
    """
    return _consultar(
        """SELECT v.placa, v.modelo, v.cor, v.ano_fabricacao, v.idmorador, m.nome
           FROM veiculo v
           JOIN morador m ON m.cpf = v.idmorador
           ORDER BY v.placa"""
    )


def inserir_veiculo(placa, cpf_morador, modelo, cor, ano):
    _executar(
        """INSERT INTO veiculo (placa, idmorador, modelo, cor, ano_fabricacao)
           VALUES (%s, %s, %s, %s, %s)""",
        (placa, cpf_morador, modelo or None, cor or None, ano),
    )


def atualizar_veiculo(placa, cpf_morador, modelo, cor, ano):
    _executar(
        """UPDATE veiculo
           SET idmorador = %s, modelo = %s, cor = %s, ano_fabricacao = %s
           WHERE placa = %s""",
        (cpf_morador, modelo or None, cor or None, ano, placa),
    )


def excluir_veiculo(placa):
    _executar("DELETE FROM veiculo WHERE placa = %s", (placa,))