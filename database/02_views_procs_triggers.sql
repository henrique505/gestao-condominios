-- OBJETOS AVANÇADOS DO BANCO DE DADOS: VIEWS, TRIGGER E PROCEDURE
-- executado automaticamente pelo script setup_banco.py logo após 01_create_sql.sql


SET search_path TO administracao_condominios;


-- 1. TRIGGER: atualiza automaticamente o status 'Ocupado' da area_comum
-- sempre que uma reserva for inserida ou removida na tabela reserva, esta função
-- verifica se existe alguma reserva ativa para aquela área e atualiza o campo

CREATE OR REPLACE FUNCTION atualizar_status_area_comum()
RETURNS TRIGGER AS $$
BEGIN
    IF (TG_OP = 'INSERT') THEN
        -- marca a área comum como ocupada assim que uma nova reserva é gravada 
        UPDATE administracao_condominios.area_comum
        SET ocupado = TRUE
        WHERE cod_area_comum = NEW.cod_area_comum;
        RETURN NEW;

    ELSIF (TG_OP = 'DELETE') THEN
        -- ao excluir uma reserva, só mantém ocupado = TRUE se ainda houver outra reserva
        UPDATE administracao_condominios.area_comum
        SET ocupado = EXISTS (
            SELECT 1
            FROM administracao_condominios.reserva
            WHERE cod_area_comum = OLD.cod_area_comum
        )
        WHERE cod_area_comum = OLD.cod_area_comum;
        RETURN OLD;
    END IF;

    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS atualiza_ocupacao_area ON reserva;

CREATE TRIGGER atualiza_ocupacao_area
AFTER INSERT OR DELETE ON reserva
FOR EACH ROW
EXECUTE FUNCTION atualizar_status_area_comum();



-- 2. PROCEDURE: registra a saída de um visitante no condomínio
-- recebe a chave primária composta da tabela Visita (apartamento, bloco, CPF e
-- data/hora de entrada) e preenche a data/hora de saída com o relógio do servidor


CREATE OR REPLACE PROCEDURE registrar_saida_visita(
    p_num_apartamento INT,
    p_id_bloco INT,
    p_cpf CHAR(11),
    p_data_hora_entrada TIMESTAMP
)
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE administracao_condominios.visita
    SET data_hora_saida = DATE_TRUNC('second', NOW()::TIMESTAMP)
    WHERE num_apartamento = p_num_apartamento
      AND idbloco = p_id_bloco
      AND cpf = p_cpf
      AND data_hora_entrada = p_data_hora_entrada;

    -- garante que a procedure avise caso nenhuma visita correspondente seja encontrada
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Registro de visita não encontrado para registrar a saída.';
    END IF;
END;
$$;


--parte 4 (rh e relatorios): views

CREATE OR REPLACE VIEW vw_relatorio_funcionarios AS
SELECT f.Matricula,
       f.Nome                AS Funcionario,
       c.Nome                AS Condominio,
       f.Data_contratacao,
       ca.Descricao          AS Cargo,
       ca.Salario_base
FROM Funcionario f
JOIN Condominio c      ON c.CNPJ = f.idCondominio
LEFT JOIN Tem t        ON t.Matricula = f.Matricula
LEFT JOIN Cargo ca     ON ca.Num_identificador = t.Num_identificador;

---relatorio completo de moradores, com apartamento, bloco e condominio
--conta telefones e veiculos de cada morador 
CREATE OR REPLACE VIEW vw_relatorio_moradores AS
SELECT m.CPF,
       m.Nome                AS Morador,
       m.Email,
       m.Data_de_nascimento,
       EXTRACT(YEAR FROM AGE(m.Data_de_nascimento))::int AS Idade,
       c.Nome                AS Condominio,
       b.Nome                AS Bloco,
       a.Num_apartamento,
       a.Andar_apartamento,
       a.Qtd_quartos,
       (SELECT COUNT(*) FROM Telefone t WHERE t.idMorador = m.CPF) AS Qtd_telefones,
       (SELECT COUNT(*) FROM Veiculo v  WHERE v.idMorador = m.CPF) AS Qtd_veiculos
FROM Morador m
JOIN Apartamento a ON a.Num_apartamento = m.idApartamento AND a.idBloco = m.idBloco
JOIN Bloco b       ON b.Cod_bloco = a.idBloco
JOIN Condominio c  ON c.CNPJ = b.idCondominio;

--resumo da folha por condominio, quantos funcionarios e quanto custa a folha base
--conta funcionarios distintos e soma o salario de cada cargo ligado a eles
CREATE OR REPLACE VIEW vw_folha_por_condominio AS
SELECT c.CNPJ,
       c.Nome                                   AS Condominio,
       COUNT(DISTINCT f.Matricula)              AS Qtd_funcionarios,
       COALESCE(SUM(ca.Salario_base), 0)        AS Folha_base_total
FROM Condominio c
LEFT JOIN Funcionario f ON f.idCondominio = c.CNPJ
LEFT JOIN Tem t         ON t.Matricula = f.Matricula
LEFT JOIN Cargo ca      ON ca.Num_identificador = t.Num_identificador
GROUP BY c.CNPJ, c.Nome;
