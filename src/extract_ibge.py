"""
Módulo de extração da API de Localidades do IBGE (Estados e Municípios).

Busca oficialmente:
  - As 27 Unidades Federativas (estados + DF) e suas regiões
  - Os 5.570 municípios brasileiros (para inferir UF e Região quando a API
    de vagas informa apenas o nome da cidade, como 'Campinas' ou 'Niterói')
"""

import re
import unicodedata
import requests

IBGE_ESTADOS_URL = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"
IBGE_MUNICIPIOS_URL = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"

# Principais municípios com nome homônimo em mais de um estado,
# mapeados para a cidade de maior população/volume econômico quando a UF não é informada.
HOMONIMOS_PRIORITARIOS = {
    "sao paulo": "sp",
    "rio de janeiro": "rj",
    "belo horizonte": "mg",
    "curitiba": "pr",
    "porto alegre": "rs",
    "campinas": "sp",
    "santos": "sp",
    "guarulhos": "sp",
    "sorocaba": "sp",
    "niteroi": "rj",
    "belem": "pa",
    "palmas": "to",
    "bonito": "ms",
    "cascavel": "pr",
    "valenca": "rj",
    "santa maria": "rs",
    "viamao": "rs",
    "caxias": "ma",
    "sao jose": "sc",
    "santana": "ap",
}


def normalizar_texto(texto: str) -> str:
    """Remove acentos, converte para minúsculas e remove espaços extras."""
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("utf-8")
    return " ".join(sem_acento.lower().strip().split())


def limpar_prefixo_estado(texto_norm: str) -> str:
    """Remove prefixos como 'estado de ', 'estado do ', 'estado da '."""
    return re.sub(r"^estado\s+d[eoa]\s+", "", texto_norm).strip()


def carregar_mapa_estados_ibge() -> dict[str, dict]:
    """Consulta a API do IBGE e retorna mapa indexado por nome e sigla da UF."""
    resp = requests.get(IBGE_ESTADOS_URL, timeout=25)
    resp.raise_for_status()
    estados = resp.json()

    mapa = {}
    for est in estados:
        info = {
            "codigo_ibge_uf": int(est["id"]),
            "uf": est["sigla"].upper(),
            "nome_estado": est["nome"],
            "regiao": est["regiao"]["nome"],
        }
        mapa[normalizar_texto(est["nome"])] = info
        mapa[normalizar_texto(est["sigla"])] = info

    return mapa


def carregar_mapa_municipios_ibge(mapa_estados: dict[str, dict]) -> dict[str, dict]:
    """
    Consulta todos os 5.570 municípios oficiais no IBGE e monta um dicionário
    {nome_municipio_normalizado: info_estado} para cidades sem ambiguidade
    (ou presentes em HOMONIMOS_PRIORITARIOS).
    """
    resp = requests.get(IBGE_MUNICIPIOS_URL, timeout=30)
    resp.raise_for_status()
    municipios = resp.json()

    agrupado: dict[str, list[dict]] = {}
    for mun in municipios:
        nome_norm = normalizar_texto(mun.get("nome", ""))
        try:
            uf_sigla = mun["microrregiao"]["mesorregiao"]["UF"]["sigla"].lower()
        except (KeyError, TypeError):
            try:
                uf_sigla = mun["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"].lower()
            except (KeyError, TypeError):
                continue

        info_uf = mapa_estados.get(uf_sigla)
        if not info_uf or not nome_norm:
            continue
        agrupado.setdefault(nome_norm, []).append(info_uf)

    mapa_mun = {}
    for nome_norm, lista_ufs in agrupado.items():
        if len(lista_ufs) == 1:
            mapa_mun[nome_norm] = lista_ufs[0]
        elif nome_norm in HOMONIMOS_PRIORITARIOS:
            uf_pref = HOMONIMOS_PRIORITARIOS[nome_norm]
            if uf_pref in mapa_estados:
                mapa_mun[nome_norm] = mapa_estados[uf_pref]

    return mapa_mun


def resolver_localidade(
    area_list: list[str] | None,
    display_name: str | None,
    mapa_estados: dict[str, dict],
    mapa_municipios: dict[str, dict] | None = None,
) -> dict:
    """
    Padroniza location.area e location.display_name da Adzuna em
    (chave_localidade, cidade, uf, nome_estado, regiao, codigo_ibge_uf).
    """
    estado_info = None
    cidade = "Não Informado"

    partes = [p.strip() for p in (area_list or []) if p and p.strip()]
    partes_filtradas = [p for p in partes if normalizar_texto(p) not in ("brasil", "brazil")]

    # Caso 0: vaga nacional sem cidade/estado (apenas "Brasil")
    if not partes_filtradas and normalizar_texto(display_name or "") in ("", "brasil", "brazil"):
        return {
            "chave_localidade": "brasil (nacional)|BR",
            "cidade": "Brasil (Nacional)",
            "uf": "BR",
            "nome_estado": "Nacional / Remoto",
            "regiao": "Nacional",
            "codigo_ibge_uf": None,
        }

    # 1) Procura estado na hierarquia area_list (inclusive tratando 'Estado de São Paulo')
    idx_estado = None
    for i, parte in enumerate(partes_filtradas):
        chave = limpar_prefixo_estado(normalizar_texto(parte))
        if chave in mapa_estados:
            estado_info = mapa_estados[chave]
            idx_estado = i
            break

    # 2) Extrai a cidade mais específica
    if idx_estado is not None:
        subniveis = partes_filtradas[idx_estado + 1 :]
        if subniveis:
            cidade = subniveis[-1]
        elif display_name:
            primeiro = display_name.split(",")[0].strip()
            if limpar_prefixo_estado(normalizar_texto(primeiro)) != normalizar_texto(estado_info["nome_estado"]):
                cidade = primeiro
    else:
        # Tenta extrair de partes_filtradas ou display_name
        if partes_filtradas:
            cidade = partes_filtradas[-1]
        elif display_name:
            pedacos = [p.strip() for p in display_name.split(",") if p.strip()]
            for p in reversed(pedacos):
                chave = limpar_prefixo_estado(normalizar_texto(p))
                if chave in mapa_estados:
                    estado_info = mapa_estados[chave]
                    break
            if pedacos:
                cidade = pedacos[0]

    # 3) Fallback inteligente: se ainda não identificou UF, consulta os 5.570 municípios do IBGE
    if not estado_info and mapa_municipios:
        candidatos = [cidade] + list(reversed(partes_filtradas))
        if display_name:
            candidatos.extend([p.strip() for p in display_name.split(",")])
        for cand in candidatos:
            cand_norm = normalizar_texto(cand)
            if cand_norm in mapa_municipios:
                estado_info = mapa_municipios[cand_norm]
                if normalizar_texto(cidade) in ("", "nao informado", "brasil", "brazil"):
                    cidade = cand
                break

    # Se ainda assim veio apenas 'Brasil' como cidade
    if not estado_info and normalizar_texto(cidade) in ("brasil", "brazil"):
        return {
            "chave_localidade": "brasil (nacional)|BR",
            "cidade": "Brasil (Nacional)",
            "uf": "BR",
            "nome_estado": "Nacional / Remoto",
            "regiao": "Nacional",
            "codigo_ibge_uf": None,
        }

    if not estado_info:
        estado_info = {
            "codigo_ibge_uf": None,
            "uf": "NI",
            "nome_estado": "Não Informado",
            "regiao": "Não Informado",
        }

    cidade_limpa = cidade[:150] if cidade else "Não Informado"
    chave_localidade = f"{normalizar_texto(cidade_limpa)}|{estado_info['uf']}"

    return {
        "chave_localidade": chave_localidade,
        "cidade": cidade_limpa,
        "uf": estado_info["uf"],
        "nome_estado": estado_info["nome_estado"],
        "regiao": estado_info["regiao"],
        "codigo_ibge_uf": estado_info["codigo_ibge_uf"],
    }
