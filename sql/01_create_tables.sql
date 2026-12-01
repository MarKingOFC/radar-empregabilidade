-- =============================================================================
-- RADAR DE EMPREGABILIDADE & DEMANDA POR CURSOS
-- Script 01: Criação do Modelo Estrela (Star Schema) no PostgreSQL (Neon)
-- =============================================================================

-- 1. DIMENSÃO: Eixos Educacionais (alinhados aos cursos do Senac)
CREATE TABLE IF NOT EXISTS dim_eixo_curso (
    id_eixo SERIAL PRIMARY KEY,
    codigo_eixo VARCHAR(50) UNIQUE NOT NULL,
    nome_eixo VARCHAR(120) NOT NULL,
    descricao TEXT
);

-- 2. DIMENSÃO: Localidades Brasileiras (padronizada com a API do IBGE)
CREATE TABLE IF NOT EXISTS dim_localidade (
    id_localidade SERIAL PRIMARY KEY,
    chave_localidade VARCHAR(200) UNIQUE NOT NULL,
    cidade VARCHAR(150) NOT NULL,
    uf CHAR(2) NOT NULL,
    nome_estado VARCHAR(80) NOT NULL,
    regiao VARCHAR(40) NOT NULL,
    codigo_ibge_uf INTEGER
);

-- 3. DIMENSÃO: Calendário (essencial para inteligência de tempo no Power BI)
CREATE TABLE IF NOT EXISTS dim_calendario (
    data DATE PRIMARY KEY,
    ano SMALLINT NOT NULL,
    mes SMALLINT NOT NULL,
    nome_mes VARCHAR(20) NOT NULL,
    trimestre SMALLINT NOT NULL,
    dia SMALLINT NOT NULL,
    dia_semana_num SMALLINT NOT NULL,
    dia_semana_nome VARCHAR(20) NOT NULL,
    ano_mes CHAR(7) NOT NULL
);

-- 4. DIMENSÃO: Habilidades / Skills extraídas das vagas
CREATE TABLE IF NOT EXISTS dim_habilidade (
    id_habilidade SERIAL PRIMARY KEY,
    nome_habilidade VARCHAR(80) UNIQUE NOT NULL,
    categoria_habilidade VARCHAR(60) NOT NULL
);

-- 5. FATO PRINCIPAL: Vagas de emprego coletadas diariamente (Adzuna Brasil)
CREATE TABLE IF NOT EXISTS fato_vagas (
    id_vaga_origem VARCHAR(80) PRIMARY KEY,
    id_eixo INTEGER NOT NULL REFERENCES dim_eixo_curso(id_eixo),
    id_localidade INTEGER NOT NULL REFERENCES dim_localidade(id_localidade),
    data_publicacao DATE NOT NULL REFERENCES dim_calendario(data),
    data_primeira_coleta DATE NOT NULL,
    data_ultima_atualizacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    titulo_vaga VARCHAR(250) NOT NULL,
    empresa VARCHAR(200),
    categoria_adzuna VARCHAR(120),
    termo_busca VARCHAR(100),
    salario_min NUMERIC(12, 2),
    salario_max NUMERIC(12, 2),
    salario_medio NUMERIC(12, 2),
    salario_mensal_estimado NUMERIC(12, 2),
    salario_estimado BOOLEAN,
    tipo_contrato VARCHAR(60),
    modalidade VARCHAR(40),
    senioridade VARCHAR(40),
    url_vaga TEXT,
    descricao_resumo TEXT
);

-- 6. FATO / PONTE: Relação N:N entre Vagas e Habilidades identificadas
CREATE TABLE IF NOT EXISTS fato_vaga_habilidades (
    id_vaga_origem VARCHAR(80) NOT NULL REFERENCES fato_vagas(id_vaga_origem) ON DELETE CASCADE,
    id_habilidade INTEGER NOT NULL REFERENCES dim_habilidade(id_habilidade),
    PRIMARY KEY (id_vaga_origem, id_habilidade)
);

-- 7. FATO COMPLEMENTAR: Indicadores Macroeconômicos (Banco Central do Brasil)
CREATE TABLE IF NOT EXISTS fato_indicadores_economicos (
    data_referencia DATE NOT NULL,
    indicador VARCHAR(40) NOT NULL,
    valor NUMERIC(10, 4) NOT NULL,
    unidade VARCHAR(30) NOT NULL,
    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (data_referencia, indicador)
);

-- 8. AUDITORIA: Histórico de execuções do robô de ETL diário
CREATE TABLE IF NOT EXISTS log_execucoes_etl (
    id_execucao SERIAL PRIMARY KEY,
    executado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    vagas_coletadas INTEGER NOT NULL DEFAULT 0,
    vagas_novas INTEGER NOT NULL DEFAULT 0,
    habilidades_vinculadas INTEGER NOT NULL DEFAULT 0,
    indicadores_atualizados INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL,
    mensagem TEXT
);

-- Garante compatibilidade evolutiva caso a tabela já exista
ALTER TABLE fato_vagas
    ADD COLUMN IF NOT EXISTS salario_mensal_estimado NUMERIC(12, 2);

-- Índices para acelerar filtros no SQL e no Power BI
CREATE INDEX IF NOT EXISTS idx_fato_vagas_eixo ON fato_vagas(id_eixo);
CREATE INDEX IF NOT EXISTS idx_fato_vagas_localidade ON fato_vagas(id_localidade);
CREATE INDEX IF NOT EXISTS idx_fato_vagas_data_pub ON fato_vagas(data_publicacao);
CREATE INDEX IF NOT EXISTS idx_fato_vagas_coleta ON fato_vagas(data_primeira_coleta);
CREATE INDEX IF NOT EXISTS idx_fato_vaga_hab_hab ON fato_vaga_habilidades(id_habilidade);
