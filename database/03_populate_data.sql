-- Scripts de registros das tabelas principais

SET search_path TO administracao_condominios;

-- 1 - condominios(10 registros)
INSERT INTO Condominio (CNPJ, Nome, Data_de_inauguracao, Cidade, Bairro, Estado) VALUES
('11.111.111/0001-11', 'Condomínio Residencial Alvorada', '2010-03-15', 'Brasília', 'Asa Sul', 'DF'),
('22.222.222/0001-22', 'Condomínio Parque das Águas', '2012-07-20', 'Brasília', 'Águas Claras', 'DF'),
('33.333.333/0001-33', 'Condomínio Jardim Botânico Prime', '2015-11-10', 'Brasília', 'Jardim Botânico', 'DF'),
('44.444.444/0001-44', 'Condomínio Vista Verde', '2014-05-02', 'Brasília', 'Asa Norte', 'DF'),
('55.555.555/0001-55', 'Condomínio Solar do Cerrado', '2018-01-25', 'Brasília', 'Sudoeste', 'DF'),
('66.666.666/0001-66', 'Condomínio Lago Sul Exclusive', '2016-09-12', 'Brasília', 'Lago Sul', 'DF'),
('77.777.777/0001-77', 'Condomínio Noroeste Eco', '2020-02-18', 'Brasília', 'Noroeste', 'DF'),
('88.888.888/0001-88', 'Condomínio Horizonte Azul', '2011-08-30', 'Taguatinga', 'Taguatinga Norte', 'DF'),
('99.999.999/0001-99', 'Condomínio Villa Toscana', '2017-04-14', 'Guará', 'Guará II', 'DF'),
('10.101.010/0001-10', 'Condomínio Portal do Sol', '2019-10-05', 'Sobradinho', 'Grande Colorado', 'DF');

-- 2 - blocos(12 registros distribuídos entre os condomínios)
INSERT INTO Bloco (idCondominio, Nome, Qtd_andares, Ano_construcao) VALUES
('11.111.111/0001-11', 'Bloco A', 6, 2010),
('11.111.111/0001-11', 'Bloco B', 6, 2011),
('22.222.222/0001-22', 'Torre Norte', 12, 2012),
('22.222.222/0001-22', 'Torre Sul', 12, 2013),
('33.333.333/0001-33', 'Bloco Ipê Amarelo', 4, 2015),
('44.444.444/0001-44', 'Bloco C', 6, 2014),
('55.555.555/0001-55', 'Bloco Girassol', 8, 2018),
('66.666.666/0001-66', 'Bloco Marina', 3, 2016),
('77.777.777/0001-77', 'Bloco Buriti', 6, 2020),
('88.888.888/0001-88', 'Bloco A', 10, 2011),
('99.999.999/0001-99', 'Bloco Florença', 8, 2017),
('10.101.010/0001-10', 'Bloco Nascente', 5, 2019);

-- 3 - apartamentos(16 registros com chave composta Num_apartamento + idBloco)
INSERT INTO Apartamento (Num_apartamento, idBloco, Andar_apartamento, Qtd_vagas, Qtd_quartos, Qtd_banheiro) VALUES
(101, 1, 1, 1, 2, 1),
(102, 1, 1, 2, 3, 2),
(201, 1, 2, 2, 3, 2),
(101, 2, 1, 1, 2, 1),
(302, 2, 3, 2, 3, 2),
(401, 3, 4, 2, 3, 2),
(802, 3, 8, 3, 4, 3),
(501, 4, 5, 2, 3, 2),
(101, 5, 1, 2, 3, 2),
(202, 6, 2, 1, 2, 1),
(301, 7, 3, 2, 3, 2),
(104, 8, 1, 3, 4, 4),
(402, 9, 4, 2, 3, 3),
(701, 10, 7, 1, 2, 1),
(603, 11, 6, 2, 3, 2),
(204, 12, 2, 1, 2, 1);

-- 4 - moradores(12 registros com CPFs válidos e 2 exemplos com Foto BYTEA)
INSERT INTO Morador (CPF, Nome, Email, Sexo, Data_de_nascimento, idApartamento, idBloco, Foto) VALUES
('52998224725', 'Ana Clara Souza', 'ana.souza@email.com', 'F', '1992-04-12', 101, 1,
 decode('89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415408d763f8cfc000000301010018dd8db00000000049454e44ae426082', 'hex')),
('11144477735', 'Bruno Henrique Lima', 'bruno.lima@email.com', 'M', '1988-09-23', 102, 1, NULL),
('15350946056', 'Camila Ferreira Rocha', 'camila.rocha@email.com', 'F', '1995-01-30', 201, 1,
 decode('89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415408d763f8cfc000000301010018dd8db00000000049454e44ae426082', 'hex')),
('71428793860', 'Daniel Alves Martins', 'daniel.martins@email.com', 'M', '1980-11-05', 101, 2, NULL),
('39053344705', 'Eduarda Gomes Pereira', 'eduarda.gomes@email.com', 'F', '1998-06-17', 302, 2, NULL),
('12345678909', 'Felipe Costa Ribeiro', 'felipe.ribeiro@email.com', 'M', '1985-03-08', 401, 3, NULL),
('98765432100', 'Gabriela Nunes Cardoso', 'gabriela.nunes@email.com', 'F', '1991-12-19', 802, 3, NULL),
('10000000019', 'Hugo Mendes Carvalho', 'hugo.carvalho@email.com', 'M', '1979-08-14', 501, 4, NULL),
('20000000027', 'Isabela Castro Dias', 'isabela.dias@email.com', 'F', '1994-07-02', 101, 5, NULL),
('30000000035', 'João Pedro Teixeira', 'joao.teixeira@email.com', 'M', '1990-02-28', 202, 6, NULL),
('40000000043', 'Larissa Moreira Barbosa', 'larissa.barbosa@email.com', 'F', '1987-10-11', 301, 7, NULL),
('50000000050', 'Marcelo Araújo Pinto', 'marcelo.pinto@email.com', 'M', '1983-05-21', 104, 8, NULL);

-- 5 - telefones(15 registros - demonstra atributo multivalorado)
INSERT INTO Telefone (idMorador, Num_telefone) VALUES
('52998224725', '61999112233'),
('52998224725', '6133224455'),
('11144477735', '61988223344'),
('15350946056', '61997334455'),
('15350946056', '61981334455'),
('71428793860', '61996445566'),
('39053344705', '61995556677'),
('12345678909', '61994667788'),
('12345678909', '6134567890'),
('98765432100', '61993778899'),
('10000000019', '61992889900'),
('20000000027', '61991990011'),
('30000000035', '61987112233'),
('40000000043', '61986223344'),
('50000000050', '61985334455');

-- 6 - veiculos(12 registros)
INSERT INTO Veiculo (Placa, idMorador, Modelo, Cor, Ano_fabricacao) VALUES
('ABC1D23', '52998224725', 'Hyundai HB20', 'Branco', 2022),
('DEF2E34', '52998224725', 'Jeep Compass', 'Cinza', 2023),
('GHI3F45', '11144477735', 'Toyota Corolla', 'Prata', 2021),
('JKL4G56', '15350946056', 'Honda Civic', 'Preto', 2020),
('MNO5H67', '71428793860', 'Volkswagen T-Cross', 'Azul', 2023),
('PQR6I78', '39053344705', 'Chevrolet Onix', 'Vermelho', 2022),
('STU7J89', '12345678909', 'Fiat Toro', 'Branco', 2021),
('VWX8K90', '98765432100', 'Nissan Kicks', 'Prata', 2024),
('YZA9L01', '10000000019', 'Ford Ranger', 'Preto', 2020),
('BCD0M12', '20000000027', 'Renault Kwid', 'Branco', 2023),
('EFG1N23', '30000000035', 'Peugeot 208', 'Cinza', 2022),
('HIJ2O34', '40000000043', 'BYD Dolphin', 'Azul', 2024);

-- 7 - areas comuns(12 registros)
INSERT INTO Area_comum (idCondominio, Nome, Capacidade, Valor_taxa_de_uso, Ocupado) VALUES
('11.111.111/0001-11', 'Salão de Festas Principal', 80, 250.00, FALSE),
('11.111.111/0001-11', 'Churrasqueira Gourmet A', 30, 100.00, FALSE),
('11.111.111/0001-11', 'Quadra Poliesportiva', 20, 0.00, FALSE),
('22.222.222/0001-22', 'Salão de Festas Torre Norte', 100, 300.00, FALSE),
('22.222.222/0001-22', 'Espaço Gourmet Piscina', 40, 150.00, FALSE),
('33.333.333/0001-33', 'Quiosque Churrasqueira 01', 25, 80.00, FALSE),
('44.444.444/0001-44', 'Salão de Jogos e Festas', 50, 120.00, FALSE),
('55.555.555/0001-55', 'Academia e Espaço Funcional', 15, 0.00, FALSE),
('66.666.666/0001-66', 'Deck Gourmet Lago', 60, 400.00, FALSE),
('77.777.777/0001-77', 'Rooftop Lounge', 45, 220.00, FALSE),
('88.888.888/0001-88', 'Churrasqueira Coberta', 35, 90.00, FALSE),
('99.999.999/0001-99', 'Salão Villa Toscana', 70, 200.00, FALSE);

-- 8 - reservas(10 registros - a Trigger atualiza Ocupado = TRUE nas áreas reservadas)
INSERT INTO Reserva (CPF, Cod_area_comum, Data_hora, Data_hora_fim, Data_pedido) VALUES
('52998224725', 1, '2026-12-05 18:00:00', '2026-12-05 23:00:00', '2026-11-20'),
('11144477735', 2, '2026-12-06 12:00:00', '2026-12-06 17:00:00', '2026-11-21'),
('15350946056', 3, '2026-12-07 09:00:00', '2026-12-07 11:00:00', '2026-11-22'),
('71428793860', 1, '2026-12-12 19:00:00', '2026-12-12 23:30:00', '2026-11-23'),
('12345678909', 4, '2026-12-10 18:00:00', '2026-12-10 22:00:00', '2026-11-24'),
('98765432100', 5, '2026-12-11 13:00:00', '2026-12-11 18:00:00', '2026-11-25'),
('20000000027', 6, '2026-12-14 11:00:00', '2026-12-14 16:00:00', '2026-11-25'),
('30000000035', 7, '2026-12-15 17:00:00', '2026-12-15 21:00:00', '2026-11-26'),
('40000000043', 8, '2026-12-16 08:00:00', '2026-12-16 10:00:00', '2026-11-27'),
('50000000050', 9, '2026-12-20 19:00:00', '2026-12-20 23:59:00', '2026-11-28');

-- 9 - cargos(10 registros)
INSERT INTO Cargo (Num_identificador, Descricao, Salario_base) VALUES
(1, 'Síndico Profissional', 5500.00),
(2, 'Zelador Chefe', 3200.00),
(3, 'Porteiro Diurno', 2200.00),
(4, 'Porteiro Noturno', 2550.00),
(5, 'Auxiliar de Limpeza', 1800.00),
(6, 'Jardineiro', 1950.00),
(7, 'Vigilante Patrimonial', 2700.00),
(8, 'Auxiliar de Manutenção Predial', 2400.00),
(9, 'Administrador Condominial', 4200.00),
(10, 'Recepcionista', 2000.00);


-- 10 - funcionarios(10 registros)
INSERT INTO Funcionario (Matricula, idCondominio, Nome, Data_contratacao) VALUES
(1001, '11.111.111/0001-11', 'Antônio Carlos Ferreira', '2018-02-10'),
(1002, '11.111.111/0001-11', 'José Roberto da Silva', '2019-06-15'),
(1003, '11.111.111/0001-11', 'Maria das Graças Oliveira', '2020-09-01'),
(1004, '22.222.222/0001-22', 'Francisco de Assis Santos', '2017-04-20'),
(1005, '22.222.222/0001-22', 'Sebastião Pereira Neto', '2021-01-12'),
(1006, '33.333.333/0001-33', 'Raimundo Nonato Costa', '2019-11-05'),
(1007, '44.444.444/0001-44', 'Tereza Cristina Almeida', '2022-03-18'),
(1008, '55.555.555/0001-55', 'Paulo Sérgio Rodrigues', '2020-07-22'),
(1009, '66.666.666/0001-66', 'Luciana Helena Castro', '2021-08-30'),
(1010, '77.777.777/0001-77', 'Geraldo Magela Ribeiro', '2023-01-10');

-- 11. tem - vinculo funcionário x cargo(10 registros)
INSERT INTO Tem (Matricula, Num_identificador) VALUES
(1001, 1),
(1002, 2),
(1003, 5),
(1004, 3),
(1005, 4),
(1006, 6),
(1007, 10),
(1008, 8),
(1009, 9),
(1010, 7);

-- 12 - visitantes(10 registros com CPFs válidos)
INSERT INTO Visitante (CPF, Nome_completo) VALUES
('60000000060', 'Carlos Eduardo Machado'),
('70000000078', 'Fernanda Beatriz Lopes'),
('80000000086', 'Rafael Augusto Moraes'),
('90000000094', 'Patrícia Helena Duarte'),
('01000000028', 'Gustavo Henrique Farias'),
('02000000046', 'Juliana Cristina Freitas'),
('03000000069', 'Ricardo Alexandre Nogueira'),
('04000000081', 'Beatriz Vitória Ramos'),
('05000000005', 'Leonardo Vinícius Campos'),
('06000000017', 'Amanda Caroline Monteiro');

-- 13 - visitas(10 registros: 7 já finalizadas e 3 em aberto para testar a Procedure)
INSERT INTO Visita (Num_apartamento, idBloco, CPF, Data_hora_entrada, Data_hora_saida) VALUES
(101, 1, '60000000060', '2026-11-28 14:00:00', '2026-11-28 16:30:00'),
(102, 1, '70000000078', '2026-11-28 18:15:00', '2026-11-28 21:00:00'),
(201, 1, '80000000086', '2026-11-29 10:00:00', '2026-11-29 12:10:00'),
(101, 2, '90000000094', '2026-11-29 15:20:00', '2026-11-29 17:45:00'),
(401, 3, '01000000028', '2026-11-29 19:00:00', '2026-11-29 22:15:00'),
(802, 3, '02000000046', '2026-11-30 08:30:00', '2026-11-30 09:40:00'),
(501, 4, '03000000069', '2026-11-30 09:00:00', '2026-11-30 10:15:00'),
-- As 3 visitas abaixo estão com Data_hora_saida = NULL (em andamento) para demonstração:
(101, 1, '04000000081', '2026-11-30 08:45:00', NULL),
(302, 2, '05000000005', '2026-11-30 09:10:00', NULL),
(101, 5, '06000000017', '2026-11-30 09:20:00', NULL);
