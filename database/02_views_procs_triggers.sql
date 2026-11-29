SET search_path TO administracao_condominios;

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