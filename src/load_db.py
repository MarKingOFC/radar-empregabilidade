"""
Módulo de carga incremental (Load) no PostgreSQL (Neon).

Usa inserção em lote (psycopg2.extras.execute_values) + UPSERT (ON CONFLICT)
para garantir duas coisas ao mesmo tempo:
  1. Idempotência: o pipeline pode rodar todo dia sem jamais duplicar dados.
  2. Alta performance: envia 500 linhas por viagem de rede (carga em segundos
     mesmo rodando no GitHub Actions).
"""

from datetime import date, timedelta
import pandas as pd
from psycopg2.extras import execute_values
from sqlalchemy import text
from config import EIXOS_SENAC, HABILIDADES_CATALOGO

NOMES_MESES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

DIAS_SEMANA = {
    0: "Segunda-feira", 1: "Terça-feira", 2: "Quarta-feira",
    3: "Quinta-feira", 4: "Sexta-feira", 5: "Sábado", 6: "Domingo",
}


def _executar_em_lote(conn, sql_insert: str, linhas: list[tuple], page_size: int = 500) -> None:
    """Executa INSERT ... VALUES %s em lotes usando a conexão nativa psycopg2."""
    if not linhas:
        return
    raw_conn = conn.connection.driver_connection
    with raw_conn.cursor() as cur:
        execute_values(cur, sql_insert, linhas, page_size=page_size)


def carregar_dim_eixos(conn) -> dict[str, int]:
    """Popula dim_eixo_curso em lote e retorna mapa {codigo_eixo: id_eixo}."""
    sql = """
        INSERT INTO dim_eixo_curso (codigo_eixo, nome_eixo, descricao)
        VALUES %s
        ON CONFLICT (codigo_eixo) DO UPDATE
        SET nome_eixo = EXCLUDED.nome_eixo,
            descricao = EXCLUDED.descricao;
    """
    linhas = [
        (e["codigo_eixo"], e["nome_eixo"], e["descricao"])
        for e in EIXOS_SENAC
    ]
    _executar_em_lote(conn, sql, linhas)

    rows = conn.execute(text("SELECT codigo_eixo, id_eixo FROM dim_eixo_curso;")).fetchall()
    return {row[0]: row[1] for row in rows}


def carregar_dim_habilidades(conn) -> dict[str, int]:
    """Popula dim_habilidade em lote e retorna mapa {nome_habilidade: id_habilidade}."""
    sql = """
        INSERT INTO dim_habilidade (nome_habilidade, categoria_habilidade)
        VALUES %s
        ON CONFLICT (nome_habilidade) DO UPDATE
        SET categoria_habilidade = EXCLUDED.categoria_habilidade;
    """
    linhas = [(nome, categoria) for nome, categoria, _ in HABILIDADES_CATALOGO]
    _executar_em_lote(conn, sql, linhas)

    rows = conn.execute(text("SELECT nome_habilidade, id_habilidade FROM dim_habilidade;")).fetchall()
    return {row[0]: row[1] for row in rows}


def carregar_dim_calendario(conn, ano_inicio: int = 2024, ano_fim: int = 2028) -> None:
    """Garante que todas as datas entre ano_inicio e ano_fim existam em dim_calendario."""
    total_existente = conn.execute(text("SELECT COUNT(*) FROM dim_calendario;")).scalar()
    data_atual = date(ano_inicio, 1, 1)
    data_fim = date(ano_fim, 12, 31)
    total_esperado = (data_fim - data_atual).days + 1

    if total_existente >= total_esperado:
        return

    linhas = []
    while data_atual <= data_fim:
        linhas.append(
            (
                data_atual,
                data_atual.year,
                data_atual.month,
                NOMES_MESES[data_atual.month],
                (data_atual.month - 1) // 3 + 1,
                data_atual.day,
                data_atual.weekday() + 1,
                DIAS_SEMANA[data_atual.weekday()],
                data_atual.strftime("%Y-%m"),
            )
        )
        data_atual += timedelta(days=1)

    sql = """
        INSERT INTO dim_calendario (
            data, ano, mes, nome_mes, trimestre, dia,
            dia_semana_num, dia_semana_nome, ano_mes
        )
        VALUES %s
        ON CONFLICT (data) DO NOTHING;
    """
    _executar_em_lote(conn, sql, linhas, page_size=500)


def carregar_dim_localidades(conn, df_localidades: pd.DataFrame) -> dict[str, int]:
    """Insere/atualiza localidades em lote e retorna mapa {chave_localidade: id_localidade}."""
    if not df_localidades.empty:
        sql = """
            INSERT INTO dim_localidade (
                chave_localidade, cidade, uf, nome_estado, regiao, codigo_ibge_uf
            )
            VALUES %s
            ON CONFLICT (chave_localidade) DO UPDATE
            SET cidade = EXCLUDED.cidade,
                uf = EXCLUDED.uf,
                nome_estado = EXCLUDED.nome_estado,
                regiao = EXCLUDED.regiao,
                codigo_ibge_uf = EXCLUDED.codigo_ibge_uf;
        """
        linhas = []
        for row in df_localidades.to_dict(orient="records"):
            cod = row.get("codigo_ibge_uf")
            linhas.append(
                (
                    row["chave_localidade"],
                    row["cidade"],
                    row["uf"],
                    row["nome_estado"],
                    row["regiao"],
                    int(cod) if pd.notna(cod) else None,
                )
            )
        _executar_em_lote(conn, sql, linhas, page_size=500)

    rows = conn.execute(text("SELECT chave_localidade, id_localidade FROM dim_localidade;")).fetchall()
    return {row[0]: row[1] for row in rows}


def carregar_fato_vagas(
    conn,
    df_vagas: pd.DataFrame,
    mapa_eixos: dict[str, int],
    mapa_localidades: dict[str, int],
) -> int:
    """
    Faz UPSERT em lote na fato_vagas e retorna quantas vagas NOVAS foram inseridas.
    """
    if df_vagas.empty:
        return 0

    antes = conn.execute(text("SELECT COUNT(*) FROM fato_vagas;")).scalar()

    sql = """
        INSERT INTO fato_vagas (
            id_vaga_origem, id_eixo, id_localidade, data_publicacao,
            data_primeira_coleta, titulo_vaga, empresa, categoria_adzuna,
            termo_busca, salario_min, salario_max, salario_medio,
            salario_mensal_estimado, salario_estimado, tipo_contrato,
            modalidade, senioridade, url_vaga, descricao_resumo
        )
        VALUES %s
        ON CONFLICT (id_vaga_origem) DO UPDATE
        SET id_localidade = EXCLUDED.id_localidade,
            data_ultima_atualizacao = CURRENT_TIMESTAMP,
            salario_min = COALESCE(EXCLUDED.salario_min, fato_vagas.salario_min),
            salario_max = COALESCE(EXCLUDED.salario_max, fato_vagas.salario_max),
            salario_medio = COALESCE(EXCLUDED.salario_medio, fato_vagas.salario_medio),
            salario_mensal_estimado = COALESCE(
                EXCLUDED.salario_mensal_estimado,
                fato_vagas.salario_mensal_estimado
            ),
            modalidade = EXCLUDED.modalidade,
            senioridade = EXCLUDED.senioridade;
    """

    linhas = []
    for row in df_vagas.to_dict(orient="records"):
        linhas.append(
            (
                row["id_vaga_origem"],
                mapa_eixos[row["codigo_eixo"]],
                mapa_localidades[row["chave_localidade"]],
                row["data_publicacao"],
                row["data_primeira_coleta"],
                row["titulo_vaga"],
                row["empresa"],
                row["categoria_adzuna"],
                row["termo_busca"],
                None if pd.isna(row["salario_min"]) else float(row["salario_min"]),
                None if pd.isna(row["salario_max"]) else float(row["salario_max"]),
                None if pd.isna(row["salario_medio"]) else float(row["salario_medio"]),
                None if pd.isna(row["salario_mensal_estimado"]) else float(row["salario_mensal_estimado"]),
                None if pd.isna(row["salario_estimado"]) else bool(row["salario_estimado"]),
                row["tipo_contrato"],
                row["modalidade"],
                row["senioridade"],
                row["url_vaga"],
                row["descricao_resumo"],
            )
        )

    _executar_em_lote(conn, sql, linhas, page_size=500)
    depois = conn.execute(text("SELECT COUNT(*) FROM fato_vagas;")).scalar()
    return depois - antes


def carregar_fato_vaga_habilidades(
    conn,
    df_skills: pd.DataFrame,
    mapa_habilidades: dict[str, int],
) -> int:
    """Insere vínculos (vaga <-> habilidade) em lote ignorando duplicatas."""
    if df_skills.empty:
        return 0

    sql = """
        INSERT INTO fato_vaga_habilidades (id_vaga_origem, id_habilidade)
        VALUES %s
        ON CONFLICT (id_vaga_origem, id_habilidade) DO NOTHING;
    """
    linhas = [
        (row["id_vaga_origem"], mapa_habilidades[row["nome_habilidade"]])
        for row in df_skills.to_dict(orient="records")
        if row["nome_habilidade"] in mapa_habilidades
    ]
    _executar_em_lote(conn, sql, linhas, page_size=1000)
    return len(linhas)


def carregar_indicadores_economicos(conn, registros_bcb: list[dict]) -> int:
    """Faz UPSERT em lote dos indicadores do Banco Central (IPCA e Selic)."""
    if not registros_bcb:
        return 0

    sql = """
        INSERT INTO fato_indicadores_economicos (
            data_referencia, indicador, valor, unidade
        )
        VALUES %s
        ON CONFLICT (data_referencia, indicador) DO UPDATE
        SET valor = EXCLUDED.valor,
            unidade = EXCLUDED.unidade,
            atualizado_em = CURRENT_TIMESTAMP;
    """
    linhas = [
        (r["data_referencia"], r["indicador"], r["valor"], r["unidade"])
        for r in registros_bcb
    ]
    _executar_em_lote(conn, sql, linhas, page_size=500)
    return len(linhas)


def saneamento_historico(conn, mapa_municipios: dict[str, dict]) -> None:
    """
    Atualiza registros históricos já existentes no banco:
      1. Recalcula salario_mensal_estimado aplicando a regra anti-outlier [4.800, 600.000]
      2. Reclassifica localidades antigas 'NI' usando o mapa oficial de municípios do IBGE
    """
    conn.execute(
        text(
            """
            UPDATE fato_vagas
            SET salario_mensal_estimado = CASE
                WHEN salario_medio BETWEEN 4800 AND 600000 THEN ROUND(salario_medio / 12.0, 2)
                ELSE NULL
            END
            WHERE salario_medio IS NOT NULL
              AND salario_mensal_estimado IS NULL
              AND salario_medio BETWEEN 4800 AND 600000;
            """
        )
    )

    from extract_ibge import normalizar_texto

    rows_ni = conn.execute(
        text("SELECT id_localidade, cidade FROM dim_localidade WHERE uf = 'NI';")
    ).fetchall()

    for id_loc_antigo, cidade in rows_ni:
        cidade_norm = normalizar_texto(cidade)
        if cidade_norm in ("brasil", "brazil"):
            nova_loc = {
                "chave_localidade": "brasil (nacional)|BR",
                "cidade": "Brasil (Nacional)",
                "uf": "BR",
                "nome_estado": "Nacional / Remoto",
                "regiao": "Nacional",
                "codigo_ibge_uf": None,
            }
        elif cidade_norm in mapa_municipios:
            info = mapa_municipios[cidade_norm]
            nova_loc = {
                "chave_localidade": f"{cidade_norm}|{info['uf']}",
                "cidade": cidade,
                "uf": info["uf"],
                "nome_estado": info["nome_estado"],
                "regiao": info["regiao"],
                "codigo_ibge_uf": info["codigo_ibge_uf"],
            }
        else:
            continue

        id_novo = conn.execute(
            text(
                """
                INSERT INTO dim_localidade (
                    chave_localidade, cidade, uf, nome_estado, regiao, codigo_ibge_uf
                )
                VALUES (
                    :chave_localidade, :cidade, :uf, :nome_estado, :regiao, :codigo_ibge_uf
                )
                ON CONFLICT (chave_localidade) DO UPDATE
                SET uf = EXCLUDED.uf
                RETURNING id_localidade;
                """
            ),
            nova_loc,
        ).scalar()

        if id_novo and id_novo != id_loc_antigo:
            conn.execute(
                text("UPDATE fato_vagas SET id_localidade = :novo WHERE id_localidade = :antigo;"),
                {"novo": id_novo, "antigo": id_loc_antigo},
            )
            conn.execute(
                text("DELETE FROM dim_localidade WHERE id_localidade = :antigo;"),
                {"antigo": id_loc_antigo},
            )


def registrar_log_execucao(
    conn,
    vagas_coletadas: int,
    vagas_novas: int,
    habilidades_vinculadas: int,
    indicadores_atualizados: int,
    status: str,
    mensagem: str,
) -> None:
    """Registra uma linha de auditoria em log_execucoes_etl."""
    stmt = text(
        """
        INSERT INTO log_execucoes_etl (
            vagas_coletadas, vagas_novas, habilidades_vinculadas,
            indicadores_atualizados, status, mensagem
        )
        VALUES (
            :vagas_coletadas, :vagas_novas, :habilidades_vinculadas,
            :indicadores_atualizados, :status, :mensagem
        );
        """
    )
    conn.execute(
        stmt,
        {
            "vagas_coletadas": vagas_coletadas,
            "vagas_novas": vagas_novas,
            "habilidades_vinculadas": habilidades_vinculadas,
            "indicadores_atualizados": indicadores_atualizados,
            "status": status,
            "mensagem": mensagem,
        },
    )
