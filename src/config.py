"""
Configurações centrais do projeto Radar de Empregabilidade & Demanda por Cursos.

Centraliza:
  - Leitura das variáveis de ambiente (.env)
  - Conexão com o PostgreSQL (Neon)
  - Definição dos 6 eixos educacionais do Senac e termos de busca na Adzuna
  - Catálogo de habilidades (skills) e padrões de busca em texto
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def get_engine():
    """Cria e retorna o engine SQLAlchemy conectado ao PostgreSQL (Neon)."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise ValueError("Variável DATABASE_URL não encontrada no ambiente ou .env.")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 15},
    )


def get_adzuna_credentials() -> tuple[str, str]:
    """Retorna (app_id, app_key) da API da Adzuna."""
    app_id = os.getenv("ADZUNA_APP_ID", "").strip()
    app_key = os.getenv("ADZUNA_APP_KEY", "").strip()
    if not app_id or not app_key:
        raise ValueError("Credenciais ADZUNA_APP_ID / ADZUNA_APP_KEY não configuradas.")
    return app_id, app_key


# 6 grandes eixos alinhados ao portfólio do Senac
# Cada eixo tem termos representativos para busca diária na Adzuna (Brasil).
# Total de requisições: 6 eixos x 3 termos x 2 páginas = 36 chamadas/dia
# (muito abaixo do limite gratuito da Adzuna).
EIXOS_SENAC = [
    {
        "codigo_eixo": "ti_dados",
        "nome_eixo": "Tecnologia da Informação e Dados",
        "descricao": "Desenvolvimento de software, análise de dados, suporte técnico, redes e nuvem.",
        "termos_busca": ["analista de dados", "desenvolvedor", "suporte tecnico ti"],
    },
    {
        "codigo_eixo": "gestao_financas",
        "nome_eixo": "Gestão, Administração e Finanças",
        "descricao": "Administração, financeiro, contabilidade, recursos humanos e logística.",
        "termos_busca": ["assistente administrativo", "analista financeiro", "recursos humanos"],
    },
    {
        "codigo_eixo": "comercio_atendimento",
        "nome_eixo": "Comércio, Vendas e Atendimento ao Cliente",
        "descricao": "Atendimento ao cliente, experiência do cliente (CX), vendas e varejo.",
        "termos_busca": ["atendimento ao cliente", "consultor de vendas", "sucesso do cliente"],
    },
    {
        "codigo_eixo": "saude_bem_estar",
        "nome_eixo": "Saúde e Bem-Estar",
        "descricao": "Enfermagem, farmácia, estética, nutrição e apoio hospitalar.",
        "termos_busca": ["tecnico de enfermagem", "farmaceutico", "esteticista"],
    },
    {
        "codigo_eixo": "gastronomia_turismo",
        "nome_eixo": "Gastronomia, Hotelaria e Turismo",
        "descricao": "Cozinha profissional, confeitaria, hotelaria, eventos e turismo.",
        "termos_busca": ["cozinheiro", "recepcionista hotel", "agente de viagens"],
    },
    {
        "codigo_eixo": "design_marketing",
        "nome_eixo": "Design, Comunicação e Marketing",
        "descricao": "Design gráfico, UX/UI, marketing digital, social media e comunicação.",
        "termos_busca": ["marketing digital", "designer grafico", "social media"],
    },
]


# Dicionário de habilidades (skills) para extração automática do texto das vagas.
# Formato: (nome_padronizado, categoria, lista_de_padroes_regex_sem_acento)
HABILIDADES_CATALOGO = [
    # Dados & TI
    ("SQL", "Dados & TI", [r"\bsql\b", r"\bpostgresql\b", r"\bmysql\b", r"\bsql server\b"]),
    ("Python", "Dados & TI", [r"\bpython\b"]),
    ("Power BI", "Dados & TI", [r"\bpower\s?bi\b", r"\bdax\b"]),
    ("Tableau", "Dados & TI", [r"\btableau\b"]),
    ("JavaScript", "Dados & TI", [r"\bjavascript\b", r"\btypescript\b", r"\bnode\.?js\b", r"\breact\b"]),
    ("Java", "Dados & TI", [r"\bjava\b"]),
    ("HTML/CSS", "Dados & TI", [r"\bhtml\b", r"\bcss\b"]),
    ("Cloud (AWS/Azure/GCP)", "Dados & TI", [r"\baws\b", r"\bazure\b", r"\bgcp\b", r"\bgoogle cloud\b", r"\bcloud\b"]),
    ("Git / GitHub", "Dados & TI", [r"\bgit\b", r"\bgithub\b", r"\bgitlab\b"]),
    ("Redes e Infraestrutura", "Dados & TI", [r"\bredes\b", r"\btcp/ip\b", r"\blinux\b", r"\bwindows server\b", r"\bactive directory\b"]),
    ("Suporte Técnico / Help Desk", "Dados & TI", [r"\bhelp\s?desk\b", r"\bservice\s?desk\b", r"\bsuporte tecnico\b", r"\bchamados\b"]),
    ("Segurança da Informação / LGPD", "Dados & TI", [r"\blgpd\b", r"\bseguranca da informacao\b", r"\bciberseguranca\b"]),
    ("Inteligência Artificial", "Dados & TI", [r"\binteligencia artificial\b", r"\bmachine learning\b", r"\bia generativa\b"]),

    # Escritório & Gestão
    ("Excel", "Escritório & Gestão", [r"\bexcel\b", r"\bplanilhas\b", r"\bvba\b"]),
    ("Pacote Office", "Escritório & Gestão", [r"\bpacote office\b", r"\bmicrosoft office\b", r"\bword\b", r"\bpowerpoint\b"]),
    ("ERP (SAP / TOTVS)", "Escritório & Gestão", [r"\bsap\b", r"\btotvs\b", r"\bprotheus\b", r"\berp\b"]),
    ("Gestão Financeira", "Escritório & Gestão", [r"\bcontas a pagar\b", r"\bcontas a receber\b", r"\bfluxo de caixa\b", r"\bconciliacao bancaria\b", r"\bfinanceiro\b"]),
    ("Contabilidade e Fiscal", "Escritório & Gestão", [r"\bcontabil\b", r"\bfiscal\b", r"\bnota fiscal\b", r"\bnfe\b", r"\btributario\b"]),
    ("RH e Departamento Pessoal", "Escritório & Gestão", [r"\bfolha de pagamento\b", r"\bdepartamento pessoal\b", r"\brecrutamento\b", r"\be-?social\b", r"\bbeneficios\b"]),
    ("Logística e Estoque", "Escritório & Gestão", [r"\bestoque\b", r"\blogistica\b", r"\binventario\b", r"\bexpedicao\b"]),
    ("Gestão de Projetos / Ágil", "Escritório & Gestão", [r"\bscrum\b", r"\bkanban\b", r"\bmetodologias ageis\b", r"\bgestao de projetos\b"]),

    # Atendimento & Vendas
    ("Atendimento ao Cliente / CX", "Atendimento & Vendas", [r"\batendimento ao cliente\b", r"\bcustomer experience\b", r"\bpos-?venda\b", r"\bsac\b", r"\bouvidoria\b"]),
    ("CRM", "Atendimento & Vendas", [r"\bcrm\b", r"\bsalesforce\b", r"\bhubspot\b", r"\bpipedrive\b", r"\bbitrix\b", r"\bzendesk\b"]),
    ("Vendas e Negociação", "Atendimento & Vendas", [r"\bnegociacao\b", r"\bprospeccao\b", r"\bfunil de vendas\b", r"\bmetas de vendas\b", r"\bcomercial\b"]),
    ("E-commerce / Varejo", "Atendimento & Vendas", [r"\be-?commerce\b", r"\bmarketplace\b", r"\bpdv\b", r"\bvarejo\b"]),

    # Saúde & Bem-Estar
    ("Enfermagem / Assistência Clínica", "Saúde & Bem-Estar", [r"\bcoren\b", r"\benfermagem\b", r"\bsinais vitais\b", r"\bmedicacao\b", r"\buti\b", r"\bhospitalar\b"]),
    ("Farmácia / Dispensação", "Saúde & Bem-Estar", [r"\bcrf\b", r"\bfarmaceutic\w*\b", r"\bdispensacao\b", r"\bmedicamentos\b", r"\banvisa\b"]),
    ("Estética e Bem-Estar", "Saúde & Bem-Estar", [r"\bestetica\b", r"\bcosmetologia\b", r"\bdermatofuncional\b", r"\blimpeza de pele\b", r"\bmassoterapia\b"]),
    ("Prontuário Eletrônico", "Saúde & Bem-Estar", [r"\bprontuario\b", r"\btasy\b", r"\bmv\b"]),

    # Gastronomia & Turismo
    ("Boas Práticas / Higiene Alimentar", "Gastronomia & Turismo", [r"\bboas praticas\b", r"\bvigilancia sanitaria\b", r"\bhigiene\b", r"\bmanipulacao de alimentos\b", r"\bappcc\b"]),
    ("Cozinha Profissional / Confeitaria", "Gastronomia & Turismo", [r"\bcozinha\b", r"\bgastronomia\b", r"\bconfeitaria\b", r"\bpanificacao\b", r"\bpreparo de alimentos\b", r"\bcardapio\b"]),
    ("Hotelaria e Reservas", "Gastronomia & Turismo", [r"\bcheck-?in\b", r"\bcheck-?out\b", r"\breservas\b", r"\bhotelaria\b", r"\bhospedagem\b", r"\bturismo\b"]),

    # Design & Marketing
    ("Marketing Digital", "Design & Marketing", [r"\bmarketing digital\b", r"\binbound\b", r"\bbranding\b", r"\bcopywriting\b"]),
    ("Tráfego Pago (Ads)", "Design & Marketing", [r"\bgoogle ads\b", r"\bmeta ads\b", r"\bfacebook ads\b", r"\btrafego pago\b", r"\bmidia paga\b"]),
    ("SEO e Google Analytics", "Design & Marketing", [r"\bseo\b", r"\bgoogle analytics\b", r"\bga4\b"]),
    ("Redes Sociais / Social Media", "Design & Marketing", [r"\bredes sociais\b", r"\bsocial media\b", r"\binstagram\b", r"\btiktok\b", r"\bcriacao de conteudo\b"]),
    ("Photoshop / Illustrator (Adobe)", "Design & Marketing", [r"\bphotoshop\b", r"\billustrator\b", r"\bpremiere\b", r"\bafter effects\b", r"\bpacote adobe\b", r"\bindesign\b"]),
    ("Figma / UX-UI", "Design & Marketing", [r"\bfigma\b", r"\bux\b", r"\bui\b", r"\bprototipacao\b"]),
    ("Canva", "Design & Marketing", [r"\bcanva\b"]),
    ("Edição de Vídeo", "Design & Marketing", [r"\bedicao de video\b", r"\bcapcut\b", r"\baudiovisual\b"]),

    # Idiomas & Soft Skills
    ("Inglês", "Idiomas & Soft Skills", [r"\bingles\b", r"\benglish\b"]),
    ("Espanhol", "Idiomas & Soft Skills", [r"\bespanhol\b"]),
    ("Comunicação", "Idiomas & Soft Skills", [r"\bcomunicacao\b", r"\bboa comunicacao\b", r"\boratoria\b"]),
    ("Liderança", "Idiomas & Soft Skills", [r"\blideranca\b", r"\bgestao de pessoas\b", r"\bgestao de equipe\b"]),
    ("Trabalho em Equipe", "Idiomas & Soft Skills", [r"\btrabalho em equipe\b", r"\bcolaboracao\b"]),
    ("Organização e Proatividade", "Idiomas & Soft Skills", [r"\borganizacao\b", r"\bproatividade\b", r"\bproativo\b"]),
]
