"""
Módulo de transformação e limpeza de dados com Pandas.

Responsabilidades:
  - Deduplicar vagas pelo ID de origem (id_vaga_origem)
  - Padronizar datas, salários e campos textuais
  - Resolver cidade/UF/região usando o mapa oficial do IBGE
  - Classificar modalidade (Remoto/Híbrido/Presencial) e senioridade
  - Extrair habilidades (skills) automaticamente do título + descrição
"""

import re
from datetime import date
import pandas as pd
from config import HABILIDADES_CATALOGO
from extract_ibge import normalizar_texto, resolver_localidade

# Pré-compila todas as expressões regulares de habilidades para ganhar velocidade
PADROES_HABILIDADES = [
    (nome, categoria, [re.compile(padrao) for padrao in padroes])
    for nome, categoria, padroes in HABILIDADES_CATALOGO
]


def classificar_modalidade(texto_norm: str) -> str:
    """Identifica se a vaga menciona trabalho remoto ou híbrido."""
    if re.search(r"\b(hibrid[oa]|modelo hibrido)\b", texto_norm):
        return "Híbrido"
    if re.search(r"\b(remoto|home office|trabalho remoto|teletrabalho|100% remoto)\b", texto_norm):
        return "Remoto"
    return "Presencial / Não Informado"


def classificar_senioridade(titulo_norm: str, texto_norm: str) -> str:
    """Infere o nível de senioridade priorizando o título da vaga."""
    if re.search(r"\b(estagi\w*|aprendiz|jovem aprendiz|trainee)\b", titulo_norm):
        return "Estágio / Aprendiz"
    if re.search(r"\b(senior|sr\.?|coordenador\w*|gerente|supervisor\w*|lider|head|especialista|tech lead)\b", titulo_norm):
        return "Sênior / Liderança"
    if re.search(r"\b(pleno|pl\.?)\b", titulo_norm):
        return "Pleno"
    if re.search(r"\b(junior|jr\.?|auxiliar|assistente)\b", titulo_norm):
        return "Júnior / Assistente"

    # Fallback leve na descrição para estágio/aprendiz
    if re.search(r"\b(vaga de estagio|jovem aprendiz)\b", texto_norm):
        return "Estágio / Aprendiz"
    return "Não Informado"


def extrair_habilidades(texto_norm: str) -> list[str]:
    """Retorna a lista de nomes padronizados de habilidades encontradas no texto."""
    encontradas = []
    for nome, _, regex_list in PADROES_HABILIDADES:
        if any(rx.search(texto_norm) for rx in regex_list):
            encontradas.append(nome)
    return encontradas


def parse_data_publicacao(created_str: str | None, fallback: date) -> date:
    """Converte string ISO da Adzuna (ex: '2026-11-28T14:22:00Z') em date."""
    if not created_str:
        return fallback
    try:
        return pd.to_datetime(created_str, utc=True).date()
    except Exception:
        return fallback


def calcular_salario_mensal(salario_anual: float | None) -> float | None:
    """
    A API da Adzuna Brasil retorna salários padronizados em base ANUAL (BRL/ano).
    Regra de qualidade de dados:
      - Descarta outliers/erros evidentes (< R$ 4.800/ano ou > R$ 600.000/ano,
        equivalente a < R$ 400/mês ou > R$ 50.000/mês).
      - Converte para estimativa mensal dividindo por 12.
    """
    if salario_anual is None:
        return None
    if salario_anual < 4800 or salario_anual > 600000:
        return None
    return round(salario_anual / 12.0, 2)


def transformar_vagas(
    vagas_brutas: list[dict],
    mapa_estados_ibge: dict[str, dict],
    mapa_municipios_ibge: dict[str, dict] | None = None,
) -> dict:
    """
    Transforma a lista bruta da Adzuna em 3 conjuntos limpos:
      - localidades: DataFrame único de cidades/UFs padronizadas com o IBGE
      - vagas: DataFrame deduplicado pronto para fato_vagas
      - vaga_habilidades: DataFrame (id_vaga_origem, nome_habilidade) para fato_vaga_habilidades
    """
    hoje = date.today()
    linhas_vagas = []
    linhas_localidades = {}
    linhas_skills = []

    for vaga in vagas_brutas:
        id_origem = str(vaga.get("id", "")).strip()
        if not id_origem:
            continue

        titulo = (vaga.get("title") or "Sem título").strip()[:250]
        descricao = (vaga.get("description") or "").strip()
        empresa = ((vaga.get("company") or {}).get("display_name") or "Não Informada").strip()[:200]
        categoria_adzuna = ((vaga.get("category") or {}).get("label") or "Não Informada").strip()[:120]

        # Localidade padronizada com IBGE (estados + 5.570 municípios)
        loc_raw = vaga.get("location") or {}
        loc = resolver_localidade(
            loc_raw.get("area"),
            loc_raw.get("display_name"),
            mapa_estados_ibge,
            mapa_municipios_ibge,
        )
        linhas_localidades[loc["chave_localidade"]] = loc

        # Salários (Adzuna retorna base anual; derivamos salario_mensal_estimado sem outliers)
        sal_min = vaga.get("salary_min")
        sal_max = vaga.get("salary_max")
        sal_min = round(float(sal_min), 2) if sal_min is not None else None
        sal_max = round(float(sal_max), 2) if sal_max is not None else None
        if sal_min is not None and sal_max is not None:
            sal_medio = round((sal_min + sal_max) / 2, 2)
        else:
            sal_medio = sal_min or sal_max
        sal_mensal = calcular_salario_mensal(sal_medio)

        sal_est_raw = vaga.get("salary_is_predicted")
        sal_estimado = str(sal_est_raw) == "1" if sal_est_raw is not None else None

        # Tipo de contrato
        contrato = vaga.get("contract_time") or vaga.get("contract_type") or "Não Informado"
        contrato_mapa = {
            "full_time": "Tempo Integral",
            "part_time": "Meio Período",
            "permanent": "Efetivo",
            "contract": "Contrato / Temporário",
        }
        tipo_contrato = contrato_mapa.get(str(contrato).lower(), str(contrato))[:60]

        # Classificações textuais e extração de habilidades
        titulo_norm = normalizar_texto(titulo)
        texto_completo_norm = normalizar_texto(f"{titulo} {descricao}")
        modalidade = classificar_modalidade(texto_completo_norm)
        senioridade = classificar_senioridade(titulo_norm, texto_completo_norm)

        data_pub = parse_data_publicacao(vaga.get("created"), fallback=hoje)
        # Garante que data_publicacao fique dentro do intervalo coberto pela dim_calendario
        if data_pub.year < 2024:
            data_pub = date(2024, 1, 1)

        linhas_vagas.append(
            {
                "id_vaga_origem": id_origem,
                "codigo_eixo": vaga.get("_codigo_eixo"),
                "chave_localidade": loc["chave_localidade"],
                "data_publicacao": data_pub,
                "data_primeira_coleta": hoje,
                "titulo_vaga": titulo,
                "empresa": empresa,
                "categoria_adzuna": categoria_adzuna,
                "termo_busca": (vaga.get("_termo_busca") or "")[:100],
                "salario_min": sal_min,
                "salario_max": sal_max,
                "salario_medio": sal_medio,
                "salario_mensal_estimado": sal_mensal,
                "salario_estimado": sal_estimado,
                "tipo_contrato": tipo_contrato,
                "modalidade": modalidade,
                "senioridade": senioridade,
                "url_vaga": vaga.get("redirect_url"),
                "descricao_resumo": descricao[:500],
            }
        )

        for skill in extrair_habilidades(texto_completo_norm):
            linhas_skills.append({"id_vaga_origem": id_origem, "nome_habilidade": skill})

    # Converte em DataFrames Pandas e remove duplicidades
    df_vagas = pd.DataFrame(linhas_vagas)
    if not df_vagas.empty:
        df_vagas = df_vagas.drop_duplicates(subset=["id_vaga_origem"], keep="first").reset_index(drop=True)

    df_localidades = pd.DataFrame(list(linhas_localidades.values()))

    df_skills = pd.DataFrame(linhas_skills)
    if not df_skills.empty:
        df_skills = df_skills.drop_duplicates(subset=["id_vaga_origem", "nome_habilidade"]).reset_index(drop=True)

    print(
        f"[Transform] Vagas únicas: {len(df_vagas)} | "
        f"Localidades únicas: {len(df_localidades)} | "
        f"Vínculos de habilidades: {len(df_skills)}"
    )

    return {
        "vagas": df_vagas,
        "localidades": df_localidades,
        "vaga_habilidades": df_skills,
    }
