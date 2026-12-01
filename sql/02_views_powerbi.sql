-- =============================================================================
-- RADAR DE EMPREGABILIDADE & DEMANDA POR CURSOS
-- Script 02: Views SQL para facilitar análises e consumo no Power BI
-- =============================================================================

-- Remove views antigas caso colunas tenham sido renomeadas
DROP VIEW IF EXISTS vw_resumo_eixos;
DROP VIEW IF EXISTS vw_ranking_habilidades;
DROP VIEW IF EXISTS vw_vagas_por_estado;
DROP VIEW IF EXISTS vw_ultima_atualizacao;

-- 1. Visão consolidada por Eixo Educacional (salário já padronizado em R$/mês)
CREATE OR REPLACE VIEW vw_resumo_eixos AS
SELECT
    e.id_eixo,
    e.nome_eixo,
    COUNT(v.id_vaga_origem) AS total_vagas,
    COUNT(v.salario_mensal_estimado) AS vagas_com_salario,
    ROUND(AVG(v.salario_mensal_estimado), 2) AS salario_mensal_medio,
    COUNT(*) FILTER (WHERE v.modalidade = 'Remoto') AS vagas_remotas,
    COUNT(*) FILTER (WHERE v.modalidade = 'Híbrido') AS vagas_hibridas
FROM dim_eixo_curso e
LEFT JOIN fato_vagas v ON v.id_eixo = e.id_eixo
GROUP BY e.id_eixo, e.nome_eixo
ORDER BY total_vagas DESC;

-- 2. Ranking de Habilidades por Eixo Educacional
CREATE OR REPLACE VIEW vw_ranking_habilidades AS
SELECT
    e.nome_eixo,
    h.nome_habilidade,
    h.categoria_habilidade,
    COUNT(DISTINCT vh.id_vaga_origem) AS total_vagas_com_habilidade,
    ROUND(AVG(v.salario_mensal_estimado), 2) AS salario_mensal_medio_vagas
FROM fato_vaga_habilidades vh
JOIN dim_habilidade h ON h.id_habilidade = vh.id_habilidade
JOIN fato_vagas v ON v.id_vaga_origem = vh.id_vaga_origem
JOIN dim_eixo_curso e ON e.id_eixo = v.id_eixo
GROUP BY e.nome_eixo, h.nome_habilidade, h.categoria_habilidade;

-- 3. Distribuição Geográfica por Estado e Região (IBGE)
CREATE OR REPLACE VIEW vw_vagas_por_estado AS
SELECT
    l.regiao,
    l.uf,
    l.nome_estado,
    COUNT(v.id_vaga_origem) AS total_vagas,
    ROUND(AVG(v.salario_mensal_estimado), 2) AS salario_mensal_medio
FROM fato_vagas v
JOIN dim_localidade l ON l.id_localidade = v.id_localidade
GROUP BY l.regiao, l.uf, l.nome_estado
ORDER BY total_vagas DESC;

-- 4. Última atualização bem-sucedida do robô (para cartão de status no Power BI)
CREATE OR REPLACE VIEW vw_ultima_atualizacao AS
SELECT
    executado_em,
    vagas_coletadas,
    vagas_novas,
    habilidades_vinculadas,
    status
FROM log_execucoes_etl
WHERE status = 'SUCESSO'
ORDER BY executado_em DESC
LIMIT 1;
