# Plano do Projeto — Radar de Empregabilidade & Demanda por Cursos

Este documento guia todas as fases do desenvolvimento e serve de referência para estudo e apresentação em entrevista.

---

## 1. Perguntas de Negócio que o Projeto Vai Responder

1. Quais **eixos educacionais** concentram o maior volume de vagas no Brasil e como essa demanda evolui mês a mês?
2. Quais **habilidades técnicas e comportamentais (skills)** aparecem com mais frequência em cada eixo?
3. Como varia a **faixa salarial média** entre eixos, cargos e regiões do país?
4. Quais **estados e cidades** apresentam maior demanda por área de atuação?
5. Como o **cenário macroeconômico** (inflação/juros) acompanha a movimentação de vagas ao longo do tempo?

---

## 2. Modelagem do Banco de Dados (PostgreSQL — Star Schema)

### Tabelas Dimensão
- **`dim_eixo_curso`**: `id_eixo`, `nome_eixo`, `palavras_chave_busca`
- **`dim_localidade`**: `id_localidade`, `cidade`, `uf`, `regiao` (padronizado com API IBGE)
- **`dim_calendario`**: `data`, `ano`, `mes`, `nome_mes`, `trimestre`, `dia_semana`
- **`dim_habilidade`**: `id_habilidade`, `nome_habilidade`, `categoria_habilidade` (ex.: Ferramenta, Idioma, Técnica, Comportamental)

### Tabelas Fato
- **`fato_vagas`**:
  - `id_vaga_origem` (PK / chave única para evitar duplicatas)
  - `id_eixo` (FK)
  - `id_localidade` (FK)
  - `data_publicacao` (FK)
  - `data_coleta`
  - `titulo_vaga`
  - `empresa`
  - `categoria_adzuna`
  - `salario_min`
  - `salario_max`
  - `tipo_contrato`
  - `url_vaga`
- **`fato_vaga_habilidades`**:
  - `id_vaga_origem` (FK)
  - `id_habilidade` (FK)
- **`fato_indicadores_economicos`**:
  - `data_referencia`, `indicador` (`IPCA`, `SELIC`), `valor`

---

## 3. Fases de Construção

### Fase 1 — Ambiente e Contas
- Instalar Python 3.12 e Git no Windows.
- Criar contas gratuitas: GitHub, Adzuna Developer e Neon (PostgreSQL).
- Criar ambiente virtual Python (`venv`) e instalar dependências do `requirements.txt`.

### Fase 2 — Extração (Python + APIs)
- Criar `src/extract_ibge.py` (coleta de estados e municípios).
- Criar `src/extract_adzuna.py` (coleta de vagas por eixo do Senac).
- Criar `src/extract_bcb.py` (coleta de indicadores econômicos).

### Fase 3 — Transformação (`pandas`)
- Padronizar nomes de cidades/estados.
- Tratar salários, datas e campos nulos.
- Extrair habilidades automaticamente a partir do título e descrição das vagas.

### Fase 4 — Carga e SQL (Neon PostgreSQL)
- Executar `sql/01_create_tables.sql` no Neon.
- Carregar dados com `UPSERT` (`ON CONFLICT DO NOTHING / DO UPDATE`) para garantir idempotência.
- Escrever queries SQL analíticas em `sql/02_analises.sql`.

### Fase 5 — Automação Diária
- Configurar `.github/workflows/daily_etl.yml` no GitHub Actions.
- Guardar chaves com segurança em *GitHub Secrets*.

### Fase 6 — Power BI e Apresentação
- Conectar o Power BI ao PostgreSQL (Neon).
- Construir relacionamentos no modelo estrela e medidas DAX.
- Criar 3 páginas: Visão Executiva, Radar de Habilidades e Guia de Atendimento ao Aluno.
- Documentar prints, insights e aprendizados no `README.md`.
