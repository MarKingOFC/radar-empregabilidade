"""
Valida a qualidade dos dados limpos gravados no PostgreSQL (Neon)
e exibe os principais indicadores já prontos para o Power BI.
"""

from sqlalchemy import text
from config import PROJECT_ROOT, get_engine


def validar_banco():
    engine = get_engine()
    sql_views = (PROJECT_ROOT / "sql" / "02_views_powerbi.sql").read_text(encoding="utf-8")

    with engine.begin() as conn:
        conn.execute(text(sql_views))
    print("[OK] Views SQL atualizadas no Neon.\n")

    with engine.connect() as conn:
        print("1) Vagas e Salário Mensal Médio por Eixo Educacional:")
        for row in conn.execute(
            text(
                "SELECT nome_eixo, total_vagas, vagas_com_salario, "
                "salario_mensal_medio, vagas_remotas FROM vw_resumo_eixos;"
            )
        ):
            print(
                f"   - {row[0]}: {row[1]} vagas | com salário limpo: {row[2]} | "
                f"média mensal: R$ {row[3]} | remotas: {row[4]}"
            )

        print("\n2) Top 10 Estados / Regiões (padronização IBGE 5.570 municípios):")
        for row in conn.execute(
            text(
                "SELECT uf, nome_estado, regiao, total_vagas, salario_mensal_medio "
                "FROM vw_vagas_por_estado LIMIT 10;"
            )
        ):
            print(f"   - {row[0]} ({row[1]} - {row[2]}): {row[3]} vagas | média mensal: R$ {row[4]}")

        print("\n3) Vagas restantes como 'NI' (Não Informado):")
        ni_total = conn.execute(
            text(
                """
                SELECT COUNT(*)
                FROM fato_vagas v
                JOIN dim_localidade l ON l.id_localidade = v.id_localidade
                WHERE l.uf = 'NI';
                """
            )
        ).scalar()
        total_geral = conn.execute(text("SELECT COUNT(*) FROM fato_vagas;")).scalar()
        pct_ni = round(100.0 * ni_total / total_geral, 2) if total_geral else 0
        print(f"   - Total geral: {total_geral} | Restantes 'NI': {ni_total} ({pct_ni}%)")

        print("\n4) Salário Mensal Estimado (sem outliers):")
        sal = conn.execute(
            text(
                """
                SELECT
                    COUNT(salario_mensal_estimado) AS qtd_limpo,
                    MIN(salario_mensal_estimado) AS min_m,
                    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salario_mensal_estimado)::numeric, 2) AS med_m,
                    MAX(salario_mensal_estimado) AS max_m
                FROM fato_vagas
                WHERE salario_mensal_estimado IS NOT NULL;
                """
            )
        ).fetchone()
        print(f"   - Qtd limpa: {sal[0]} | Mín: R$ {sal[1]} | Mediana: R$ {sal[2]} | Máx: R$ {sal[3]}")

        print("\n5) Histórico de execuções do ETL:")
        for row in conn.execute(
            text(
                "SELECT id_execucao, executado_em, vagas_coletadas, vagas_novas, status "
                "FROM log_execucoes_etl ORDER BY id_execucao DESC LIMIT 5;"
            )
        ):
            print(f"   - #{row[0]} | {row[1]} | coletadas={row[2]} | novas={row[3]} | {row[4]}")


if __name__ == "__main__":
    validar_banco()
