# Guia Fase 6 — Conexão e Construção do Dashboard no Power BI

Este guia te leva passo a passo para conectar o **Power BI Desktop** ao seu banco **PostgreSQL no Neon** e montar um dashboard de portfólio com visual executivo.

---

## 1. Conectar o Power BI Desktop ao PostgreSQL (Neon)

Pegue os dados da sua `DATABASE_URL` no arquivo `.env`:
```text
postgresql://USUARIO:SENHA@SERVIDOR_NEON/NOME_BANCO?sslmode=require
```

No **Power BI Desktop**:
1. Clique em **Obter Dados (Get Data)** → **Mais...** → pesquise **PostgreSQL** → **Banco de dados PostgreSQL** → **Conectar**.
2. Preencha:
   - **Servidor:** cole apenas o host (ex.: `ep-xxxx-xxxx.us-east-2.aws.neon.tech`)
   - **Banco de dados:** geralmente `neondb`
   - **Modo de Conectividade de Dados:** deixe **Importar** *(mais rápido para gráficos e medidas DAX)*.
3. Na tela de credenciais:
   - Escolha a aba **Banco de Dados (Database)** à esquerda.
   - **Nome de usuário:** seu usuário do Neon (ex.: `neondb_owner`).
   - **Senha:** sua senha do Neon.
   - Clique em **Conectar** *(se aparecer aviso sobre criptografia SSL, clique em OK — o Neon usa SSL por padrão)*.
4. No **Navegador**, marque estas **8 tabelas/views**:
   - `fato_vagas`
   - `fato_vaga_habilidades`
   - `fato_indicadores_economicos`
   - `dim_eixo_curso`
   - `dim_localidade`
   - `dim_calendario`
   - `dim_habilidade`
   - `vw_ultima_atualizacao`
5. Clique em **Carregar**.

---

## 2. Verificar o Modelo Estrela (Exibição de Modelo)

Vá no ícone de **Exibição de Modelo** (lateral esquerda do Power BI) e confira se os relacionamentos estão assim:

- `dim_eixo_curso[id_eixo]` (1) ──▶ (*) `fato_vagas[id_eixo]`
- `dim_localidade[id_localidade]` (1) ──▶ (*) `fato_vagas[id_localidade]`
- `dim_calendario[data]` (1) ──▶ (*) `fato_vagas[data_publicacao]`
- `fato_vagas[id_vaga_origem]` (1) ──▶ (*) `fato_vaga_habilidades[id_vaga_origem]`
- `dim_habilidade[id_habilidade]` (1) ──▶ (*) `fato_vaga_habilidades[id_habilidade]`

> **Dica de ouro em Power BI:** No relacionamento entre `fato_vagas` e `fato_vaga_habilidades`, mantenha a direção do filtro como **Única** ou habilite **Ambas** apenas se quiser que selecionar uma habilidade na página 2 filtre o salário médio das vagas na `fato_vagas`. Outra prática excelente (que brilha em entrevistas!) é manter direção única e usar `TREATAS` ou `CROSSFILTER` dentro das medidas DAX.

---

## 3. Medidas DAX Essenciais (crie uma tabela `_Medidas`)

No Power BI, clique em **Inserir Dados**, crie uma tabela vazia chamada `_Medidas` e adicione estas medidas:

```dax
Total Vagas =
DISTINCTCOUNT(fato_vagas[id_vaga_origem])
```

```dax
Salário Mensal Médio =
AVERAGE(fato_vagas[salario_mensal_estimado])
```

```dax
Salário Mensal Mediano =
MEDIAN(fato_vagas[salario_mensal_estimado])
```

```dax
% Vagas com Salário =
DIVIDE(
    CALCULATE([Total Vagas], NOT ISBLANK(fato_vagas[salario_mensal_estimado])),
    [Total Vagas],
    0
)
```

```dax
% Vagas Remotas =
DIVIDE(
    CALCULATE([Total Vagas], fato_vagas[modalidade] = "Remoto"),
    [Total Vagas],
    0
)
```

```dax
Vagas com Habilidade =
DISTINCTCOUNT(fato_vaga_habilidades[id_vaga_origem])
```

```dax
% Presença da Habilidade =
DIVIDE(
    [Vagas com Habilidade],
    [Total Vagas],
    0
)
```

```dax
Vagas Últimos 7 Dias =
VAR UltimaData = MAX(fato_vagas[data_publicacao])
RETURN
CALCULATE(
    [Total Vagas],
    DATESINPERIOD(dim_calendario[data], UltimaData, -7, DAY)
)
```

```dax
Última Atualização ETL =
FORMAT(MAX(vw_ultima_atualizacao[executado_em]), "dd/MM/yyyy HH:mm")
```

---

## 4. Desenho das 3 Páginas do Dashboard

### Página 1 — Visão Executiva do Mercado
- **Cartões (KPIs) no topo:** `Total Vagas`, `Salário Mensal Mediano`, `% Vagas Remotas`, `Última Atualização ETL`.
- **Gráfico de Barras Horizontais:** `Total Vagas` por `dim_eixo_curso[nome_eixo]`.
- **Mapa Coroplético (ou Barras por UF):** `Total Vagas` por `dim_localidade[nome_estado]` (filtrando `uf <> "BR"` e `uf <> "NI"` no mapa!).
- **Gráfico de Linha:** Evolução semanal/mensal de `Total Vagas` (`dim_calendario[ano_mes]`) + linha complementar com `IPCA_MENSAL` ou `SELIC_META` (`fato_indicadores_economicos`).
- **Segmentadores (Filtros):** `dim_localidade[regiao]`, `fato_vagas[modalidade]`, `fato_vagas[senioridade]`.

### Página 2 — Radar de Habilidades (Oportunidades de Cursos)
- **Objetivo de negócio:** Responder *"Quais habilidades estão sendo mais pedidas em cada eixo para criarmos ou atualizarmos cursos?"*
- **Segmentador destacado no topo:** `dim_eixo_curso[nome_eixo]` (botões horizontais).
- **Gráfico de Barras Horizontais (Top 15):** `Vagas com Habilidade` por `dim_habilidade[nome_habilidade]` com rótulo de `% Presença da Habilidade`.
- **Gráfico de Dispersão (Scatter Plot):** Eixo X = `Vagas com Habilidade` (demanda), Eixo Y = `Salário Mensal Médio` (valorização), Legenda = `dim_habilidade[categoria_habilidade]`. *(Destaque imediato para habilidades com alta demanda e alto salário!)*
- **Matriz:** `nome_eixo` nas linhas × `categoria_habilidade` nas colunas.

### Página 3 — Guia de Atendimento ao Aluno (CX)
- **Objetivo de negócio:** Ferramenta prática conectada à sua rotina no atendimento do Senac — o consultor filtra o **Estado** e a **Área de Interesse** do candidato e mostra dados reais de empregabilidade.
- **Filtros grandes no topo:** `dim_localidade[nome_estado]`, `dim_eixo_curso[nome_eixo]`, `fato_vagas[senioridade]` (ex.: *Estágio / Aprendiz* e *Júnior / Assistente*).
- **Cartões de orientação:** Vagas abertas na região, Salário mediano da área, Top 3 habilidades exigidas.
- **Tabela interativa de vagas reais:** `titulo_vaga`, `empresa`, `cidade`, `modalidade`, `salario_mensal_estimado` e link clicável (`url_vaga` configurado na categoria de dados **URL da Web** com ícone de link!).

---

## 5. Rodapé Obrigatório (Atribuição da API)
Em todas as páginas do dashboard, adicione uma caixa de texto discreta no rodapé:
> `Fontes públicas: Jobs by Adzuna (adzuna.com.br) • IBGE Localidades • Banco Central do Brasil (SGS)`
