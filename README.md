# Radar de Empregabilidade & Demanda por Cursos

Projeto de Análise de Dados de ponta a ponta (**APIs Públicas → Python ETL → PostgreSQL na Nuvem → GitHub Actions → Power BI**) voltado para monitorar diariamente o mercado de trabalho brasileiro nos principais eixos de educação profissional.

## Problema de Negócio

Monitorar continuamente quais áreas, cargos e habilidades técnicas possuem maior demanda e melhor remuneração por região do Brasil, gerando inteligência para:
1. **Planejamento de portfólio de cursos:** identificar habilidades em alta para criar ou atualizar trilhas formativas.
2. **Orientação no atendimento ao aluno:** oferecer dados atualizados de empregabilidade, faixa salarial e requisitos do mercado por estado e senioridade.

## Eixos Educacionais Monitorados

1. Tecnologia da Informação e Dados
2. Gestão, Administração e Finanças
3. Comércio, Vendas e Atendimento ao Cliente
4. Saúde e Bem-Estar
5. Gastronomia, Hotelaria e Turismo
6. Design, Comunicação e Marketing

## Arquitetura do Projeto

```text
APIs Públicas (Adzuna Brasil + IBGE Estados/Municípios + Banco Central SGS)
        │
        ▼
Python ETL (Extração, Limpeza, Padronização Geográfica e Extração de Skills)
        │  ▲
        │  └── Automação diária via GitHub Actions (06h00 BRT)
        ▼
PostgreSQL na Nuvem (Neon) — Modelo Estrela (Star Schema) + Log de Auditoria
        │
        ▼
Power BI (Dashboard Interativo de 3 Páginas + Medidas DAX)
```

## Destaques de Qualidade de Dados (Data Cleaning)

Durante a validação exploratória da primeira carga, foram identificados e tratados dois problemas reais de dados:

- **Enriquecimento Geográfico (IBGE 5.570 municípios):** Vagas informadas apenas com o nome da cidade (ex.: *Campinas*, *Niterói*, *Guarulhos*) inicialmente caíam sem UF (`21,2%` como `NI`). Ao cruzar com a API oficial de municípios do IBGE, a taxa de registros sem localização caiu para **0,54%** (**99,46% de cobertura geográfica**).
- **Normalização Salarial e Tratamento de Outliers:** A API da Adzuna Brasil retorna salários em base anual e inclui ocasionais erros de preenchimento (ex.: valores abaixo de R\$ 400/mês). O pipeline preserva o valor bruto para auditoria e gera a coluna limpa `salario_mensal_estimado` (divisão por 12 + filtro de faixa válida entre R\$ 400/mês e R\$ 50.000/mês).
- **Idempotência (Carga Incremental):** Uso de `UPSERT` (`ON CONFLICT`) em todas as tabelas fato e dimensão, permitindo execuções diárias sem duplicar vagas e acumulando série histórica real.

## Estrutura de Pastas

```text
radar-empregabilidade/
├── .github/workflows/
│   └── daily_etl.yml            # Robô diário no GitHub Actions (06h00 BRT)
├── docs/
│   ├── plano-do-projeto.md      # Escopo, perguntas de negócio e modelagem
│   ├── guia-github-actions.md   # Passo a passo para publicar e ativar automação
│   └── guia-power-bi.md         # Conexão ao Neon, medidas DAX e layout das 3 telas
├── sql/
│   ├── 01_create_tables.sql     # DDL do Modelo Estrela (8 tabelas + índices)
│   ├── 02_views_powerbi.sql     # Views analíticas prontas para o Power BI
│   └── 03_consultas_estudo.sql  # Consultas SQL (JOIN, CTE, Window Functions)
├── src/
│   ├── config.py                # Eixos, catálogo de 45+ habilidades e conexão DB
│   ├── extract_ibge.py          # API IBGE (27 UFs + 5.570 municípios)
│   ├── extract_adzuna.py        # API Adzuna Brasil (coleta paginada por eixo)
│   ├── extract_bcb.py           # API Banco Central (IPCA mensal e Selic Meta)
│   ├── transform.py             # Limpeza, modalidade, senioridade e skills (Pandas)
│   ├── load_db.py               # Carga incremental (UPSERT) e auditoria no Neon
│   ├── run_etl.py               # Orquestrador principal do pipeline diário
│   ├── db_setup.py              # Inicialização das tabelas no PostgreSQL
│   ├── validate_data.py         # Relatório de qualidade dos dados gravados
│   └── test_connections.py      # Validação inicial das credenciais e APIs
├── .env.example                 # Modelo de variáveis de ambiente (sem senhas)
├── .gitignore                   # Proteção de .env, venv e temporários
├── requirements.txt             # Dependências Python
└── README.md
```

## Como Executar Localmente

```bash
# 1. Criar e ativar ambiente virtual
python -m venv .venv
.venv\Scripts\activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Copiar .env.example para .env e preencher suas chaves (Adzuna e Neon)
copy .env.example .env

# 4. Executar o pipeline completo de ETL
python src/run_etl.py

# 5. Validar qualidade dos dados no banco
python src/validate_data.py
```

## Fontes de Dados e Atribuição

- **Vagas de emprego:** Dados públicos fornecidos pela API da Adzuna — *Jobs by Adzuna* (https://www.adzuna.com.br).
- **Localidades brasileiras:** API oficial de Localidades do IBGE (Estados e Municípios).
- **Indicadores econômicos:** API de Dados Abertos do Banco Central do Brasil (SGS — IPCA e Selic).

> **Privacidade e LGPD:** Este projeto utiliza exclusivamente dados públicos de APIs abertas e oficiais. Nenhum dado interno ou pessoal de alunos/clientes é utilizado.

## Status do Projeto

- [x] Fase 1: Configuração do ambiente (Python, Git, contas Adzuna, Neon e GitHub)
- [x] Fase 2: Extração de dados com Python (APIs Adzuna, IBGE e BCB)
- [x] Fase 3: Limpeza, padronização geográfica, salários mensais e extração de habilidades (`pandas`)
- [x] Fase 4: Modelagem Estrela e carga incremental no PostgreSQL (Neon)
- [x] Fase 5: Workflow de automação diária criado (`.github/workflows/daily_etl.yml`) — pronto para push no GitHub
- [ ] Fase 6: Construção e publicação do Dashboard no Power BI (guia e medidas DAX prontos em `docs/guia-power-bi.md`)
