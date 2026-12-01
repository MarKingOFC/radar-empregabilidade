"""
Script de teste de conexões da Fase 1.
Valida:
  1. Leitura segura das variáveis do arquivo .env (sem exibir senhas)
  2. Conexão com a API da Adzuna (Brasil)
  3. Conexão com a API do IBGE (Localidades)
  4. Conexão com o banco PostgreSQL no Neon
"""

import os
from pathlib import Path
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Carrega as variáveis do arquivo .env localizado na raiz do projeto
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def testar_env() -> bool:
    print("1) Verificando arquivo .env...")
    variaveis = ["ADZUNA_APP_ID", "ADZUNA_APP_KEY", "DATABASE_URL"]
    ok = True
    for var in variaveis:
        valor = os.getenv(var, "").strip()
        if not valor or "cole_su" in valor or "seu_" in valor:
            print(f"   [ERRO] {var} não preenchida corretamente.")
            ok = False
        else:
            print(f"   [OK] {var} carregada (tamanho: {len(valor)} caracteres).")
    return ok


def testar_adzuna() -> bool:
    print("\n2) Testando API da Adzuna (Brasil)...")
    app_id = os.getenv("ADZUNA_APP_ID", "").strip()
    app_key = os.getenv("ADZUNA_APP_KEY", "").strip()

    url = "https://api.adzuna.com/v1/api/jobs/br/search/1"
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": 1,
        "what": "analista de dados",
    }

    try:
        resp = requests.get(url, params=params, timeout=20)
        if resp.status_code == 200:
            dados = resp.json()
            total = dados.get("count", 0)
            vagas = dados.get("results", [])
            exemplo = vagas[0].get("title") if vagas else "Nenhuma vaga retornada"
            print(f"   [OK] Adzuna respondeu! Total encontrado para 'analista de dados': {total}")
            print(f"   Exemplo de vaga: {exemplo}")
            return True
        else:
            print(f"   [ERRO] Status HTTP {resp.status_code}. Verifique APP_ID e APP_KEY.")
            return False
    except Exception as exc:
        print(f"   [ERRO] Falha ao conectar na Adzuna: {type(exc).__name__}")
        return False


def testar_ibge() -> bool:
    print("\n3) Testando API do IBGE (Estados brasileiros)...")
    url = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"
    try:
        resp = requests.get(url, timeout=20)
        if resp.status_code == 200:
            estados = resp.json()
            print(f"   [OK] IBGE respondeu! Total de UFs retornadas: {len(estados)}")
            return True
        else:
            print(f"   [ERRO] Status HTTP {resp.status_code} no IBGE.")
            return False
    except Exception as exc:
        print(f"   [ERRO] Falha ao conectar no IBGE: {type(exc).__name__}: {exc}")
        return False


def testar_neon() -> bool:
    print("\n4) Testando conexão com o PostgreSQL no Neon...")
    database_url = os.getenv("DATABASE_URL", "").strip()

    # Garante compatibilidade caso a string comece com postgres:// em vez de postgresql://
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    try:
        engine = create_engine(database_url)
        with engine.connect() as conn:
            versao = conn.execute(text("SELECT version();")).scalar()
            print(f"   [OK] Conectado ao Neon! Versão: {versao.split(',')[0]}")
        return True
    except Exception as exc:
        print(f"   [ERRO] Falha ao conectar no Neon: {type(exc).__name__}")
        return False


if __name__ == "__main__":
    print("=== Teste de Conexões: Radar de Empregabilidade ===\n")
    env_ok = testar_env()
    if not env_ok:
        print("\nCorrija o arquivo .env antes de testar as conexões externas.")
        raise SystemExit(1)

    adzuna_ok = testar_adzuna()
    ibge_ok = testar_ibge()
    neon_ok = testar_neon()

    print("\n=== Resumo ===")
    if adzuna_ok and ibge_ok and neon_ok:
        print("SUCESSO TOTAL! Todas as conexões estão funcionando.")
    else:
        print("Alguma conexão falhou. Veja os detalhes acima.")
        raise SystemExit(1)
