-- script de criacao do banco (postgresql)
-- pra recriar o banco rode python setup_banco.py na raiz do projeto
--
-- apartamento tem chave composta (num_apartamento, idbloco), entao o 101 pode existir em varios blocos
-- por isso morador e visita guardam o idbloco tambem
--
-- cpf e telefone ficam so com digitos, sem ponto, traco ou parenteses
-- telefone e char(11) com ddd e numero, celular tem 11 digitos e fixo tem 10

CREATE SCHEMA IF NOT EXISTS administracao_condominios;
SET search_path TO administracao_condominios;

CREATE TABLE Condominio (
    CNPJ VARCHAR(18) PRIMARY KEY,
    Nome VARCHAR(100) NOT NULL,
    Data_de_inauguracao DATE,
    Cidade VARCHAR(100) NOT NULL,
    Bairro VARCHAR(100) NOT NULL,
    Estado CHAR(2) NOT NULL
);

CREATE TABLE Bloco (
    Cod_bloco SERIAL PRIMARY KEY,
    idCondominio VARCHAR(18) NOT NULL,
    Nome VARCHAR(50),
    Qtd_andares INT,
    Ano_construcao INT
);

CREATE TABLE Apartamento (
    Num_apartamento INT,
    idBloco INT NOT NULL,
    Andar_apartamento INT,
    Qtd_vagas INT,
    Qtd_quartos INT,
    Qtd_banheiro INT,
    PRIMARY KEY (Num_apartamento, idBloco)
);

CREATE TABLE Morador (
    CPF CHAR(11) PRIMARY KEY,
    Nome VARCHAR(100) NOT NULL,
    Email VARCHAR(100),
    Sexo CHAR(1),
    Data_de_nascimento DATE,
    idApartamento INT NOT NULL,
    idBloco INT NOT NULL,
    Foto BYTEA,
    CONSTRAINT ck_morador_cpf CHECK (CPF ~ '^[0-9]{11}$')
);

CREATE TABLE Telefone (
    idMorador CHAR(11),
    Num_telefone CHAR(11),
    PRIMARY KEY (idMorador, Num_telefone),
    CONSTRAINT ck_telefone_numero CHECK (Num_telefone ~ '^[0-9]{10,11} ?$') -- char(11) completa o fixo de 10 digitos com um espaco
);

CREATE TABLE Veiculo (
    Placa VARCHAR(10) PRIMARY KEY,
    idMorador CHAR(11) NOT NULL,
    Modelo VARCHAR(50),
    Cor VARCHAR(30),
    Ano_fabricacao INT
);

CREATE TABLE Area_comum (
    Cod_area_comum SERIAL PRIMARY KEY,
    idCondominio VARCHAR(18) NOT NULL,
    Nome VARCHAR(100) NOT NULL,
    Capacidade INT,
    Valor_taxa_de_uso DECIMAL(10, 2),
    Ocupado BOOLEAN DEFAULT FALSE
);

CREATE TABLE Reserva (
    CPF CHAR(11),
    Cod_area_comum INT,
    Data_hora TIMESTAMP,
    Data_hora_fim TIMESTAMP NOT NULL,
    Data_pedido DATE NOT NULL,
    PRIMARY KEY (CPF, Cod_area_comum, Data_hora),
    CONSTRAINT ck_reserva_intervalo CHECK (Data_hora_fim > Data_hora)
);

CREATE TABLE Funcionario (
    Matricula INT PRIMARY KEY,
    idCondominio VARCHAR(18) NOT NULL,
    Nome VARCHAR(100) NOT NULL,
    Data_contratacao DATE
);

CREATE TABLE Cargo (
    Num_identificador INT PRIMARY KEY,
    Descricao VARCHAR(100) NOT NULL,
    Salario_base DECIMAL(10, 2)
);

CREATE TABLE Tem (
    Matricula INT,
    Num_identificador INT NOT NULL,
    PRIMARY KEY (Matricula, Num_identificador)
);

CREATE TABLE Visitante (
    CPF CHAR(11) PRIMARY KEY,
    Nome_completo VARCHAR(100) NOT NULL,
    CONSTRAINT ck_visitante_cpf CHECK (CPF ~ '^[0-9]{11}$')
);

CREATE TABLE Visita (
    Num_apartamento INT,
    idBloco INT,
    CPF CHAR(11),
    Data_hora_entrada TIMESTAMP,
    Data_hora_saida TIMESTAMP,
    PRIMARY KEY (Num_apartamento, idBloco, CPF, Data_hora_entrada)
);

ALTER TABLE Bloco ADD CONSTRAINT fk_bloco_condominio FOREIGN KEY (idCondominio) REFERENCES Condominio (CNPJ);
ALTER TABLE Apartamento ADD CONSTRAINT fk_apto_bloco FOREIGN KEY (idBloco) REFERENCES Bloco (Cod_bloco);
ALTER TABLE Morador ADD CONSTRAINT fk_morador_apto FOREIGN KEY (idApartamento, idBloco) REFERENCES Apartamento (Num_apartamento, idBloco);
ALTER TABLE Telefone ADD CONSTRAINT fk_tel_morador FOREIGN KEY (idMorador) REFERENCES Morador (CPF);
ALTER TABLE Veiculo ADD CONSTRAINT fk_veiculo_morador FOREIGN KEY (idMorador) REFERENCES Morador (CPF);
ALTER TABLE Area_comum ADD CONSTRAINT fk_area_condominio FOREIGN KEY (idCondominio) REFERENCES Condominio (CNPJ);
ALTER TABLE Reserva ADD CONSTRAINT fk_reserva_morador FOREIGN KEY (CPF) REFERENCES Morador (CPF);
ALTER TABLE Reserva ADD CONSTRAINT fk_reserva_area FOREIGN KEY (Cod_area_comum) REFERENCES Area_comum (Cod_area_comum);
ALTER TABLE Funcionario ADD CONSTRAINT fk_func_condominio FOREIGN KEY (idCondominio) REFERENCES Condominio (CNPJ);
ALTER TABLE Tem ADD CONSTRAINT fk_tem_func FOREIGN KEY (Matricula) REFERENCES Funcionario (Matricula);
ALTER TABLE Tem ADD CONSTRAINT fk_tem_cargo FOREIGN KEY (Num_identificador) REFERENCES Cargo (Num_identificador);
ALTER TABLE Visita ADD CONSTRAINT fk_visita_apto FOREIGN KEY (Num_apartamento, idBloco) REFERENCES Apartamento (Num_apartamento, idBloco);
ALTER TABLE Visita ADD CONSTRAINT fk_visita_visitante FOREIGN KEY (CPF) REFERENCES Visitante (CPF);
