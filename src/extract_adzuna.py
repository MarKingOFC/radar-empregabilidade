"""
Módulo de extração de vagas brasileiras na API da Adzuna.

Percorre os 6 eixos educacionais definidos em config.EIXOS_SENAC,
coletando páginas de resultados e respeitando os limites da API gratuita.
"""

import time
import requests
from config import EIXOS_SENAC, get_adzuna_credentials

ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs/br/search/{page}"


def extrair_vagas_adzuna(paginas_por_termo: int = 2, resultados_por_pagina: int = 50) -> list[dict]:
    """
    Coleta vagas na API da Adzuna para todos os eixos do Senac.

    Args:
        paginas_por_termo: Quantidade de páginas por termo de busca (padrão: 2).
        resultados_por_pagina: Máximo permitido pela Adzuna é 50.

    Returns:
        Lista de dicionários brutos de vagas, enriquecidos com codigo_eixo e termo_busca.
    """
    app_id, app_key = get_adzuna_credentials()
    vagas_brutas = []

    for eixo in EIXOS_SENAC:
        codigo_eixo = eixo["codigo_eixo"]
        nome_eixo = eixo["nome_eixo"]
        print(f"[Adzuna] Coletando eixo: {nome_eixo}...")

        for termo in eixo["termos_busca"]:
            for pagina in range(1, paginas_por_termo + 1):
                url = ADZUNA_BASE_URL.format(page=pagina)
                params = {
                    "app_id": app_id,
                    "app_key": app_key,
                    "results_per_page": resultados_por_pagina,
                    "what": termo,
                    "sort_by": "date",
                }

                try:
                    resp = requests.get(url, params=params, timeout=25)
                    if resp.status_code != 200:
                        print(
                            f"   [AVISO] Termo '{termo}' pág {pagina}: "
                            f"HTTP {resp.status_code}"
                        )
                        break

                    resultados = resp.json().get("results", [])
                    if not resultados:
                        break

                    for vaga in resultados:
                        vaga["_codigo_eixo"] = codigo_eixo
                        vaga["_termo_busca"] = termo
                        vagas_brutas.append(vaga)

                    # Pausa curta para respeitar o limite de requisições por minuto
                    time.sleep(0.4)

                except requests.RequestException as exc:
                    print(f"   [AVISO] Falha em '{termo}' pág {pagina}: {type(exc).__name__}")
                    break

    print(f"[Adzuna] Total bruto coletado nesta execução: {len(vagas_brutas)} registros.")
    return vagas_brutas
