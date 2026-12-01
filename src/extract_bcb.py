"""
Módulo de extração de indicadores macroeconômicos da API do Banco Central (BCB SGS).

Séries coletadas:
  - 433: IPCA - variação mensal (% a.m.)
  - 432: Taxa Selic Meta definida pelo Copom (% a.a.)
"""

from datetime import date, timedelta
import requests

SERIES_BCB = [
    {"codigo": 433, "indicador": "IPCA_MENSAL", "unidade": "% a.m."},
    {"codigo": 432, "indicador": "SELIC_META", "unidade": "% a.a."},
]


def extrair_indicadores_bcb(meses_historico: int = 24) -> list[dict]:
    """
    Consulta a API oficial do Banco Central (SGS) nos últimos N meses
    e retorna registros padronizados prontos para carga no PostgreSQL.
    """
    hoje = date.today()
    inicio = hoje - timedelta(days=meses_historico * 31)
    data_inicial_str = inicio.strftime("%d/%m/%Y")
    data_final_str = hoje.strftime("%d/%m/%Y")

    registros = []

    for serie in SERIES_BCB:
        url = (
            f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie['codigo']}/dados"
            f"?formato=json&dataInicial={data_inicial_str}&dataFinal={data_final_str}"
        )
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        dados = resp.json()

        # Para a Selic (que é diária), pegamos o último registro de cada mês
        # para manter a série limpa e comparável mensalmente no Power BI.
        por_mes = {}
        for item in dados:
            dia_s, mes_s, ano_s = item["data"].split("/")
            dt = date(int(ano_s), int(mes_s), int(dia_s))
            valor = float(item["valor"].replace(",", "."))

            if serie["indicador"] == "SELIC_META":
                chave_mes = date(dt.year, dt.month, 1)
                por_mes[chave_mes] = valor
            else:
                registros.append(
                    {
                        "data_referencia": dt,
                        "indicador": serie["indicador"],
                        "valor": valor,
                        "unidade": serie["unidade"],
                    }
                )

        if serie["indicador"] == "SELIC_META":
            for dt_mes, valor in sorted(por_mes.items()):
                registros.append(
                    {
                        "data_referencia": dt_mes,
                        "indicador": serie["indicador"],
                        "valor": valor,
                        "unidade": serie["unidade"],
                    }
                )

    return registros
