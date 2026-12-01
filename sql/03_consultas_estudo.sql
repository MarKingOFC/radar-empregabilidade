-- =============================================================================
-- RADAR DE EMPREGABILIDADE & DEMANDA POR CURSOS
-- Script 03: Consultas SQL para estudo e treino de entrevistas de Analista de Dados
-- Você pode copiar e rodar cada consulta direto no "SQL Editor" do Neon!
-- =============================================================================

-- 1. Volume de vagas e participação percentual por eixo do Senac
SELECT
    e.nome_eixo,
    COUNT(v.id_vaga_origem) AS total_vagas,
    ROUND(100.0 * COUNT(v.id_vaga_origem) / SUM(COUNT(v.id_vaga_origem)) OVER (), 2) AS pct_total
FROM fato_vagas v
JOIN dim_eixo_curso e ON e.id_eixo = v.id_eixo
GROUP BY e.nome_eixo
ORDER BY total_vagas DESC;

-- 2. Top 10 habilidades mais exigidas no mercado brasileiro
SELECT
    h.nome_habilidade,
    h.categoria_habilidade,
    COUNT(DISTINCT vh.id_vaga_origem) AS qtd_vagas
FROM fato_vaga_habilidades vh
JOIN dim_habilidade h ON h.id_habilidade = vh.id_habilidade
GROUP BY h.nome_habilidade, h.categoria_habilidade
ORDER BY qtd_vagas DESC
LIMIT 10;

-- 3. Top 3 habilidades DENTRO de cada eixo (usando CTE + Window Function RANK)
WITH ranking_skills AS (
    SELECT
        e.nome_eixo,
        h.nome_habilidade,
        COUNT(DISTINCT vh.id_vaga_origem) AS qtd_vagas,
        DENSE_RANK() OVER (
            PARTITION BY e.nome_eixo
            ORDER BY COUNT(DISTINCT vh.id_vaga_origem) DESC
        ) AS posicao
    FROM fato_vaga_habilidades vh
    JOIN dim_habilidade h ON h.id_habilidade = vh.id_habilidade
    JOIN fato_vagas v ON v.id_vaga_origem = vh.id_vaga_origem
    JOIN dim_eixo_curso e ON e.id_eixo = v.id_eixo
    GROUP BY e.nome_eixo, h.nome_habilidade
)
SELECT nome_eixo, posicao, nome_habilidade, qtd_vagas
FROM ranking_skills
WHERE posicao <= 3
ORDER BY nome_eixo, posicao;

-- 4. Distribuição por senioridade e modalidade
SELECT
    senioridade,
    modalidade,
    COUNT(*) AS total_vagas
FROM fato_vagas
GROUP BY senioridade, modalidade
ORDER BY total_vagas DESC;

-- 5. Últimos indicadores econômicos do Banco Central (IPCA e Selic)
SELECT
    data_referencia,
    indicador,
    valor,
    unidade
FROM fato_indicadores_economicos
ORDER BY data_referencia DESC, indicador
LIMIT 12;
