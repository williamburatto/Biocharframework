"""Organização das abas do app: as do perfil escolhido no topo e as demais agrupadas numa aba só.

O perfil é escolhido na barra lateral (app.py) e guardado em st.session_state["perfil"].
Para mudar as abas de um perfil, edite PERFIS (posições na lista de rótulos de app_pt.py):
 0 Início rápido · 1 Meu município · 2 Ranking PR e SC · 3 Brasil — áreas degradadas · 4 Duas vantagens
 5 Mercados de carbono · 6 Resumo da operação · 7 Crédito, P2P e parceiros · 8 Validação (literatura)
 9 Framework (artigo GCB) · 10 Distribuição do VPL · 11 Fluxo do empréstimo · 12 Sensibilidade
 13 Solos (BDsolos) · 14 Dados · 15 Painel da cooperativa · 16 Usina de biocarvão · 17 Carbono e certificação
"""

ROTULO_TECNICO = "Análises técnicas"
ROTULO_TECNICO_EN = "Technical analyses"

PERFIS = {
    "geral": (0, 1, 3, 5, 17, 18, 6, 7, 15, 16, 19),
    "produtor": (0, 1, 4, 7, 6),
    "cooperativa": (15, 18, 7, 16, 17, 0, 2, 3, 1, 5),
    "agroindustria": (16, 17, 18, 15, 5, 3),
    "fintech": (7, 18, 6, 11, 10, 12, 5, 17, 15),
    "pesquisador": (17, 19, 9, 8, 3, 12, 13, 14),
    "todas": tuple(range(20)),
}

NOMES_PERFIS = {
    "pt": {"geral": "Visão geral", "produtor": "Produtor rural", "cooperativa": "Cooperativa", "agroindustria": "Agroindústria",
           "fintech": "Fintech / investidor", "pesquisador": "Pesquisador", "todas": "Todas as abas"},
    "en": {"geral": "Overview", "produtor": "Farmer", "cooperativa": "Cooperative", "agroindustria": "Agro-industry",
           "fintech": "Fintech / investor", "pesquisador": "Researcher", "todas": "All tabs"},
}

DESCRICOES = {
    "pt": {"geral": "As abas principais para conhecer o app.",
           "produtor": "Vale a pena aplicar biocarvão na minha área?",
           "cooperativa": "Quais cooperados podem usar biocarvão, quanto comprar em conjunto e quem enviar à fintech.",
           "agroindustria": "Custo de produzir biocarvão com o próprio resíduo, preço de venda e carbono.",
           "fintech": "Fontes de crédito, P2P, risco, fundo e mercados de carbono.",
           "pesquisador": "Método, validação, sensibilidade e dados.",
           "todas": "Todas as 18 abas, sem agrupamento."},
    "en": {"geral": "The main tabs to get to know the app.",
           "produtor": "Is biochar worth it on my land?",
           "cooperativa": "Which members can use biochar, how much to buy jointly and whom to send to the fintech.",
           "agroindustria": "Cost of making biochar from own residue, selling price and carbon.",
           "fintech": "Credit sources, P2P, risk, fund and carbon markets.",
           "pesquisador": "Method, validation, sensitivity and data.",
           "todas": "All 18 tabs, ungrouped."},
}

# rótulos renomeados sem mexer nos textos de app_pt.py (índices do gerador do app em inglês)
RENOMEAR = {"Crédito embutido e fundo": "Crédito, P2P e parceiros",
            "Embedded credit and fund": "Credit, P2P and partners"}

# ícones das abas (mesma ordem da lista de rótulos) e da aba que agrupa as demais
ICONES = ("🧭", "📍", "🏆", "🗺️", "⚖️", "💱", "📋", "🏦", "🔬", "📄", "📊", "💸", "🎚️", "🌱", "🗂️", "🤝", "🏭", "🧮", "📈", "🌍")
ICONE_TECNICO = "🛠️"

# compatibilidade: abas da visão geral
ESSENCIAIS = PERFIS["geral"]


def perfil_atual(st):
    estado = getattr(st, "session_state", {}) or {}
    try:
        p = estado.get("perfil", "geral")
    except Exception:
        p = "geral"
    return p if p in PERFIS else "geral"


def criar_abas(st, rotulos, rotulo_tecnico=ROTULO_TECNICO, perfil=None):
    """Cria as abas e devolve uma por rótulo, na ordem original da lista."""
    perfil = perfil or perfil_atual(st)
    rotulos = [RENOMEAR.get(r, r) for r in rotulos]
    ess = [i for i in PERFIS[perfil] if i < len(rotulos)]
    tec = [i for i in range(len(rotulos)) if i not in ess]
    ic = lambda i: f"{ICONES[i]} {rotulos[i]}" if i < len(ICONES) else rotulos[i]  # noqa: E731
    topo = st.tabs([ic(i) for i in ess] + ([f"{ICONE_TECNICO} {rotulo_tecnico}"] if tec else []))
    saida = [None] * len(rotulos)
    for k, i in enumerate(ess):
        saida[i] = topo[k]
    if tec:
        with topo[-1]:
            internas = st.tabs([ic(i) for i in tec])
        for k, i in enumerate(tec):
            saida[i] = internas[k]
    return saida
