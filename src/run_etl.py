"""
Script principal do pipeline diário de ETL:
  1. EXTRACT   -> Coleta dados das APIs IBGE, Adzuna (Brasil) e Banco Central (BCB)
  2. TRANSFORM -> Limpa, deduplica, padroniza localidades e extrai habilidades (Pandas)
  3. LOAD      -> Carrega incrementalmente no PostgreSQL (Neon) e registra log de auditoria

Uso:
    python src/run_etl.py
"""

from config import PROJECT_ROOT, get_engine
from extract_adzuna import extrair_vagas_adzuna
from extract_bcb import extrair_indicadores_bcb
from extract_ibge import carregar_mapa_estados_ibge, carregar_mapa_municipios_ibge
from load_db import (
    carregar_dim_calendario,
    carregar_dim_eixos,
    carregar_dim_habilidades,
    carregar_dim_localidades,
    carregar_fato_vaga_habilidades,
    carregar_fato_vagas,
    carregar_indicadores_economicos,
    registrar_log_execucao,
    saneamento_historico,
)
from sqlalchemy import text
from transform import transformar_vagas


def executar_pipeline():
    print("=== Iniciando Pipeline ETL: Radar de Empregabilidade ===\n")
    engine = get_engine()

    try:
        # 0. Garante esquema e views atualizados (seguro rodar sempre via IF NOT EXISTS)
        sql_ddl = (PROJECT_ROOT / "sql" / "01_create_tables.sql").read_text(encoding="utf-8")
        sql_views = (PROJECT_ROOT / "sql" / "02_views_powerbi.sql").read_text(encoding="utf-8")
        with engine.begin() as conn:
            conn.execute(text(sql_ddl))
            conn.execute(text(sql_views))

        # 1. EXTRACT
        print("[1/3] EXTRACT: Consultando APIs públicas...")
        mapa_estados = carregar_mapa_estados_ibge()
        mapa_municipios = carregar_mapa_municipios_ibge(mapa_estados)
        print(
            f"   [IBGE] {len(mapa_estados) // 2} UFs e "
            f"{len(mapa_municipios)} municípios únicos carregados."
        )

        vagas_brutas = extrair_vagas_adzuna(paginas_por_termo=2, resultados_por_pagina=50)

        try:
            indicadores_bcb = extrair_indicadores_bcb(meses_historico=24)
            print(f"   [BCB] {len(indicadores_bcb)} registros de IPCA/Selic coletados.")
        except Exception as exc_bcb:
            # Se a API do BCB oscilar em algum dia, não interrompe a carga de vagas
            print(f"   [AVISO BCB] Não foi possível coletar indicadores hoje: {type(exc_bcb).__name__}")
            indicadores_bcb = []

        # 2. TRANSFORM
        print("\n[2/3] TRANSFORM: Limpando dados e extraindo habilidades...")
        dados_limpos = transformar_vagas(vagas_brutas, mapa_estados, mapa_municipios)
        df_vagas = dados_limpos["vagas"]
        df_localidades = dados_limpos["localidades"]
        df_skills = dados_limpos["vaga_habilidades"]

        # 3. LOAD
        print("\n[3/3] LOAD: Gravando no PostgreSQL (Neon)...")
        with engine.begin() as conn:
            mapa_eixos = carregar_dim_eixos(conn)
            mapa_habilidades = carregar_dim_habilidades(conn)
            carregar_dim_calendario(conn)
            mapa_localidades = carregar_dim_localidades(conn, df_localidades)

            vagas_novas = carregar_fato_vagas(conn, df_vagas, mapa_eixos, mapa_localidades)
            skills_vinculadas = carregar_fato_vaga_habilidades(conn, df_skills, mapa_habilidades)
            indicadores_salvos = carregar_indicadores_economicos(conn, indicadores_bcb)
            saneamento_historico(conn, mapa_municipios)

            registrar_log_execucao(
                conn=conn,
                vagas_coletadas=len(df_vagas),
                vagas_novas=vagas_novas,
                habilidades_vinculadas=skills_vinculadas,
                indicadores_atualizados=indicadores_salvos,
                status="SUCESSO",
                mensagem="Carga diária concluída com sucesso.",
            )

        print("\n=== Pipeline concluído com SUCESSO! ===")
        print(f"   Vagas únicas processadas : {len(df_vagas)}")
        print(f"   Vagas NOVAS inseridas    : {vagas_novas}")
        print(f"   Vínculos de habilidades  : {skills_vinculadas}")
        print(f"   Indicadores BCB salvos   : {indicadores_salvos}")

    except Exception as exc:
        print(f"\n[ERRO] Falha durante o pipeline: {type(exc).__name__}: {exc}")
        try:
            with engine.begin() as conn:
                registrar_log_execucao(
                    conn=conn,
                    vagas_coletadas=0,
                    vagas_novas=0,
                    habilidades_vinculadas=0,
                    indicadores_atualizados=0,
                    status="ERRO",
                    mensagem=f"{type(exc).__name__}: {str(exc)[:300]}",
                )
        except Exception:
            pass
        raise


if __name__ == "__main__":
    executar_pipeline()
