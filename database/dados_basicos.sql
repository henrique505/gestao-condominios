-- dados minimos pra conseguir cadastrar moradores, 1 condominio, 2 blocos e 8 apartamentos
-- carregado com python setup_banco.py --basico
SET search_path TO administracao_condominios;

INSERT INTO Condominio (CNPJ, Nome, Data_de_inauguracao, Cidade, Bairro, Estado)
VALUES ('11.111.111/0001-11', 'Condominio Central', '2010-03-15', 'Brasilia', 'Asa Sul', 'DF');

INSERT INTO Bloco (idCondominio, Nome, Qtd_andares, Ano_construcao)
VALUES ('11.111.111/0001-11', 'Bloco A', 5, 2010),
       ('11.111.111/0001-11', 'Bloco B', 5, 2012);

-- os mesmos numeros existem nos dois blocos, a chave do apartamento e (numero, bloco)
-- o idbloco vem da tabela bloco em vez de assumir que o cod_bloco e 1 ou 2
INSERT INTO Apartamento (Num_apartamento, idBloco, Andar_apartamento, Qtd_vagas, Qtd_quartos, Qtd_banheiro)
SELECT n.num, b.Cod_bloco, n.andar, n.vagas, n.quartos, n.banheiros
FROM Bloco b
CROSS JOIN (VALUES (101, 1, 1, 2, 1),
                   (102, 1, 1, 3, 2),
                   (201, 2, 2, 3, 2),
                   (202, 2, 2, 4, 3)) AS n(num, andar, vagas, quartos, banheiros)
WHERE b.idCondominio = '11.111.111/0001-11';