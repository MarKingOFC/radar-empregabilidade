# Guia Fase 5 — Publicar no GitHub e Ativar Automação Diária

Com o arquivo `.github/workflows/daily_etl.yml`, o **GitHub Actions** vai rodar o seu script `src/run_etl.py` todos os dias às **06h00 (horário de Brasília)** — gratuitamente e mesmo com o seu computador desligado.

---

## Passo 1: Criar o repositório no GitHub
1. Acesse https://github.com/new
2. Em **Repository name**, digite: `radar-empregabilidade`
3. Em **Description**, coloque: `Pipeline de ETL diário (Python + APIs Adzuna/IBGE/BCB + PostgreSQL Neon + Power BI) para análise de empregabilidade e demanda por cursos.`
4. Deixe como **Public** (para aparecer no seu portfólio!).
5. **NÃO** marque "Add a README file" nem ".gitignore" (nós já temos os arquivos prontos).
6. Clique em **Create repository**.

---

## Passo 2: Enviar o projeto do seu PC para o GitHub
Abra o terminal dentro da pasta `radar-empregabilidade` e execute (substituindo `SEU_USUARIO` pelo seu nome de usuário no GitHub):

```bash
git init
git branch -M main
git add .
git status
```

> **Checagem de segurança obrigatória:** Antes de dar commit, confirme no `git status` que o arquivo **`.env` NÃO aparece na lista** (ele está protegido pelo `.gitignore`).

Depois, envie o código:

```bash
git commit -m "feat: pipeline ETL completo e automacao diaria"
git remote add origin https://github.com/SEU_USUARIO/radar-empregabilidade.git
git push -u origin main
```

---

## Passo 3: Cadastrar as 3 chaves secretas (GitHub Secrets)
Como o `.env` nunca vai para o GitHub, você guarda as senhas no cofre seguro do repositório:

1. No seu repositório no GitHub, vá em **Settings** → **Secrets and variables** → **Actions**.
2. Clique em **New repository secret** e crie exatamente estas **3 secrets** (copiando os valores do seu `.env` local):
   - `ADZUNA_APP_ID`
   - `ADZUNA_APP_KEY`
   - `DATABASE_URL`

---

## Passo 4: Testar a automação na hora!
1. Clique na aba **Actions** do seu repositório no GitHub.
2. No menu esquerdo, clique em **ETL Diario - Radar de Empregabilidade**.
3. Clique no botão **Run workflow** → **Run workflow**.
4. Aguarde ~1 minuto: o ícone ficará **verde** e você verá na tabela `log_execucoes_etl` do Neon a execução feita direto pela nuvem do GitHub!
