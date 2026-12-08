"""
Aba "Mercados de carbono": em qual mercado o crédito do biocarvão brasileiro pode ser vendido, a partir de que
preço a operação se viabiliza e até onde cada mercado permite ir (limites e prazos), com base no artigo da
GCB Bioenergy (Tabela 3, Figuras 1 e 3) e nas regras atualizadas de cada mercado.

O app chama render_mercados(...) dentro da aba. Os textos em português e inglês ficam aqui, para que o gerador
da versão em inglês (gerar_app_en.py) não precise de novos índices.
"""

from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import pandas as pd

import bdsolos
import estilo
from assistente import BIOCARVOES, TXT, montar_cenario
from mercados import MERCADOS, comparar_mercados, tabela_mercados
from regioes import avaliar_municipios
from simulador import PADROES, checar_padrao
from validacao import PRECOS_VIAVEIS_ETS, PRESETS_BIOCARVAO

ROTULO_MERCADOS = "Mercados de carbono"
ROTULO_MERCADOS_EN = "Carbon markets"

ORDEM = ["CRCF", "SBCE", "GX", "EUETS", "UKETS", "CA"]

# Cenários do artigo GCB (soja, solo corrigido com calcário): (adubação, biocarvão, dose t/ha)
CENARIOS = {"S4": ("sem_adubacao", "verde", 2.0), "S2": ("sem_adubacao", "lenhoso", 2.0),
            "S3": ("sem_adubacao", "lodo", 2.0), "S5": ("sem_adubacao", "verde", 1.0),
            "S1": ("completa", "lenhoso", 2.0), "barra": None}

DESAFIO_EN = {
    "Alto custo da biomassa; exige subsídio": "High biomass cost; requires subsidy",
    "Custo e estratégias de implantação": "Cost and deployment strategies",
    "Falta de transparência na cadeia de biomassa": "Lack of transparency in the biomass chain",
    "Barreiras regulatórias e difusão de mercado": "Regulatory barriers and market diffusion",
    "Custos operacionais e flutuação do preço de energia": "Operating costs and energy price volatility",
}

# Acesso a partir do Brasil: hoje / futuro (condicionado) / fora. Quando e como.
ACESSO = {
    "CRCF": {"status": "hoje",
             "quando_pt": "Hoje", "quando_en": "Today",
             "como_pt": "Venda no mercado voluntário certificado (Puro.earth, metodologia de biocarvão do CRCF/Puro), "
                        "aberto a projetos de qualquer país.",
             "como_en": "Sale in the certified voluntary market (Puro.earth, CRCF/Puro biochar methodology), open to "
                        "projects from any country."},
    "SBCE": {"status": "futuro",
             "quando_pt": "Após credenciamento da metodologia (não antes de 2028)", "quando_en": "After methodology accreditation (not before 2028)",
             "como_pt": "Como CRVE (crédito verificado) usado pelos setores regulados, até o limite do Plano Nacional de "
                        "Alocação. Depende do credenciamento da metodologia de biocarvão; a agropecuária primária não é "
                        "setor regulado, mas pode gerar créditos.",
             "como_en": "As CRVE (verified credit) used by regulated sectors, up to the National Allocation Plan limit. "
                        "Depends on accreditation of a biochar methodology; primary agriculture is not a regulated "
                        "sector but can generate credits."},
    "GX": {"status": "futuro",
           "quando_pt": "Quando o JCM Brasil–Japão operar", "quando_en": "Once the Brazil–Japan JCM operates",
           "como_pt": "O J-Credit só emite para projetos no Japão; para o Brasil, o caminho é o mecanismo bilateral "
                      "JCM (memorando assinado, ainda sem metodologia de biocarvão). Uso limitado a 10% das emissões.",
           "como_en": "J-Credit only issues for projects in Japan; for Brazil the route is the bilateral JCM "
                      "(memorandum signed, no biochar methodology yet). Use capped at 10% of emissions."},
    "EUETS": {"status": "futuro",
              "quando_pt": "A partir de 2036", "quando_en": "From 2036",
              "como_pt": "Hoje não aceita biocarvão (a revisão propõe só BioCCS e DACCS). A meta de 2040 da UE prevê até "
                         "5% de créditos internacionais de alta qualidade (Artigo 6) a partir de 2036.",
              "como_en": "Does not accept biochar today (the review proposes only BioCCS and DACCS). The EU 2040 target "
                         "allows up to 5% high-quality international credits (Article 6) from 2036."},
    "UKETS": {"status": "fora",
              "quando_pt": "—", "quando_en": "—",
              "como_pt": "Remoções entram a partir de 2029, mas só de projetos no Reino Unido.",
              "como_en": "Removals enter from 2029, but only from UK projects."},
    "CA": {"status": "fora",
           "quando_pt": "—", "quando_en": "—",
           "como_pt": "Os protocolos aprovados não incluem biocarvão e os offsets vêm de projetos nos EUA.",
           "como_en": "Approved protocols do not include biochar and offsets come from US projects."},
}
COR_STATUS = {"hoje": estilo.VERDE, "futuro": estilo.AMARELO, "fora": estilo.VERMELHO}
FUNDO_STATUS = {"hoje": "#E6F2EA", "futuro": "#FBF1DC", "fora": "#F8E3E1"}

ARQ_CENARIOS = Path(__file__).with_name("mercados_cenarios.csv")
ORDEM_CEN = ["S4", "S5", "S2", "S3", "S1"]
CURTO = {"pt": {"CRCF": "Puro/CRCF", "SBCE": "SBCE", "GX": "Japão (GX)", "EUETS": "EU ETS", "UKETS": "UK ETS",
                "CA": "Califórnia", "NENHUM": "Sem carbono"},
         "en": {"CRCF": "Puro/CRCF", "SBCE": "SBCE", "GX": "Japan (GX)", "EUETS": "EU ETS", "UKETS": "UK ETS",
                "CA": "California", "NENHUM": "No carbon"}}

# Calendário: (ano, chave, texto pt, texto en)
CALENDARIO = [
    ("2026", "CRCF", "Puro/CRCF: venda voluntária já possível", "Puro/CRCF: voluntary sales already possible"),
    ("2026", "SBCE", "SBCE: fim da fase 1, regulamentação (art. 50)", "SBCE: end of phase 1, regulation (art. 50)"),
    ("2027", "SBCE", "SBCE: fase 2, operacionalização do relato", "SBCE: phase 2, reporting set-up"),
    ("2028–29", "SBCE", "SBCE: fase 3, só monitoramento e relato; CRVE depende de metodologia credenciada",
     "SBCE: phase 3, monitoring and reporting only; CRVE needs an accredited methodology"),
    ("a definir", "GX", "JCM Brasil–Japão: metodologia e acordo operacional", "Brazil–Japan JCM: methodology and operating agreement"),
    ("2029", "UKETS", "UK ETS: remoções no mercado (só projetos no Reino Unido)", "UK ETS: removals in the market (UK projects only)"),
    ("2036", "EUETS", "UE: até 5% de créditos internacionais (Artigo 6)", "EU: up to 5% international credits (Article 6)"),
]

T = {
    "pt": {
        "titulo": "Em qual mercado vender o carbono do biocarvão — e até onde",
        "intro": ("Mesmo solo, lavoura e biocarvão (barra lateral); muda só o mercado onde o crédito é vendido. A "
                  "análise segue o artigo da GCB Bioenergy (preços da Tabela 3, critérios da Figura 1, calendário do "
                  "SBCE da Figura 3), com regras e preços atualizados de cada mercado."),
        "filtros": "**Cenário e municípios analisados**",
        "cenario": "Cenário",
        "cen_nomes": {"S4": "S4 · Áreas sem adubação, biocarvão de resíduo verde (artigo, recomendado)",
                      "S2": "S2 · Áreas sem adubação, biocarvão de madeira",
                      "S3": "S3 · Áreas sem adubação, biocarvão de lodo",
                      "S5": "S5 · Áreas sem adubação, resíduo verde, 1 t/ha",
                      "S1": "S1 · Lavoura com adubação completa, biocarvão de madeira",
                      "barra": "Barra lateral (todos os parâmetros do modo avançado)"},
        "zero": ("**Nenhum município fica viável neste cenário.** Em lavoura já adubada, o biocarvão aumenta pouco a "
                 "produção (no artigo, o cenário S1 também deu zero) e nem o carbono mais caro paga a operação. O "
                 "biocarvão se viabiliza em **áreas sem adubação ou degradadas** (cenários S4 e S5): escolha um deles "
                 "acima. A maior chance encontrada aqui foi de {p}%."),
        "estados": "Estados", "minp": "Mínimo de perfis por município", "limiar": "Limiar de viabilidade P(VPL>0)",
        "nsim": "Simulações por município",
        "nota_nsim": "Use pelo menos 10.000 simulações para que a contagem de viáveis não mude entre rodadas.",
        "a": "1. Onde o crédito brasileiro pode ser vendido",
        "legenda": [("hoje", "Pode vender hoje a partir do Brasil"), ("futuro", "Possível no futuro ou condicionado"),
                    ("fora", "Fora de alcance para projetos no Brasil")],
        "cartao": {"hipotese": "hipótese de cenário", "preco": "Preço", "limite": "Limite", "quando": "Quando", "viaveis": "Municípios viáveis",
                   "de": "de", "aceita": "Biocarvão"},
        "v": "2. Municípios viáveis em cada cenário",
        "v_intro": ("Quantos municípios ficam viáveis em cada combinação de cenário do artigo e mercado de carbono. "
                    "Escolha um cenário e um mercado para ver no mapa e na lista quais são."),
        "v_cen": {"S4": "S4 · sem adubação, resíduo verde", "S5": "S5 · sem adubação, resíduo verde 1 t/ha",
                  "S2": "S2 · sem adubação, madeira", "S3": "S3 · sem adubação, lodo",
                  "S1": "S1 · lavoura adubada, madeira"},
        "v_cen_curto": {"S4": "S4", "S5": "S5", "S2": "S2", "S3": "S3", "S1": "S1"},
        "v_matriz": "**Municípios viáveis por cenário e mercado** (de {tot})",
        "v_eixo_c": "Cenário", "v_eixo_m": "Mercado", "v_val": "Municípios viáveis",
        "v_sel_c": "Cenário", "v_sel_m": "Mercado",
        "v_k1": "Municípios viáveis", "v_k2": "Do total analisado", "v_k3": "Crédito médio dos viáveis",
        "v_lista": "**Municípios viáveis — {c} · {m}**",
        "v_pres": "**Em quais cenários cada município é viável** (mercado {m})",
        "v_pres_n": "Cenários viáveis", "v_nenhum": "Nenhum município viável nesta combinação.",
        "v_calc": "Calcular os 5 cenários para estes filtros", "v_lento": ("Os resultados prontos valem para PR e SC "
                  "com no mínimo 3 perfis. Para outros filtros, clique para calcular (2.000 simulações por município; "
                  "pode levar alguns minutos)."),
        "v_fonte": "Resultados pré-calculados com {n} simulações por município.",
        "v_cols": {"uf": "UF", "municipio": "Município", "prob_vpl_com_carbono": "Chance de se pagar",
                   "aumento_pct_ano1": "Aumento ano 1 (%)", "credito_tco2e_ha": "Crédito (tCO₂e/ha)",
                   "fonte_solo": "Fonte do solo"},
        "b": "3. A partir de que preço a operação se viabiliza",
        "b_intro": "A linha mostra quantos municípios ficam viáveis em cada preço do carbono; as faixas abaixo, onde "
                   "está o preço de cada mercado. Onde a faixa de um mercado cruza a parte alta da curva, ele viabiliza "
                   "o biocarvão.",
        "eixo_x": "Preço do carbono (US$/tCO₂e)", "eixo_y": "Municípios viáveis", "mercado": "Mercado",
        "status": "Acesso", "st_nome": {"hoje": "hoje", "futuro": "futuro", "fora": "fora de alcance"},
        "limiares": "**Preço mínimo do carbono para viabilizar**",
        "pct": "{p}% dos municípios", "nunca": "não alcança até US$ 250",
        "dentro": "Mercados nessa faixa: {m}", "nenhum": "nenhum mercado atual",
        "sem_c": "**Sem carbono:** {n} de {tot} municípios já são viáveis só com o aumento de produção.",
        "c": "4. Até onde e quando cada mercado se abre",
        "c_intro": "O teto de cada mercado (limite de uso) e o calendário. Hoje, o caminho é o voluntário certificado; "
                   "o SBCE e o JCM são os próximos; a UE só a partir de 2036.",
        "c_col": {"mercado": "Mercado", "status": "Acesso a partir do Brasil", "quando": "Quando", "como": "Como e até onde",
                  "limite": "Limite de uso"},
        "d": "5. O biocarvão passa na certificação?",
        "d_intro": "Critérios dos padrões comparados no artigo (Figura 1; limites de Lin et al., 2025). Puro e CRCF "
                   "exigem H/Corg < 0,7, alinhado ao EBC.",
        "d_seu": "O seu (barra lateral)", "t_verde": "Resíduo verde", "t_lenhoso": "Madeira", "t_lodo": "Lodo de esgoto", "padrao": "Padrão", "criterio": "Critérios",
        "e": "6. Detalhes",
        "regras": "Regras, preços e fontes de cada mercado (atualize os preços antes de publicar)",
        "artigo": "Preços viáveis apontados no artigo (Tabela 3)",
        "art_col": {"pais": "País", "ets": "Mercado", "preco": "Preço viável", "desafio": "Desafio"},
        "sel": "Mercado para listar os municípios", "top": "Municípios viáveis no mercado selecionado",
        "tab": {"mercado": "Mercado", "tipo": "Tipo", "biocarvao": "Biocarvão aceito?", "limite": "Limite de uso",
                "preco_usd": "Preço (US$/t)", "fonte_preco": "Fonte do preço", "situacao": "Situação"},
        "rank_cols": {"uf": "UF", "municipio": "Município", "aumento_pct_ano1": "Aumento ano 1 (%)",
                      "credito_tco2e_ha": "Crédito (tCO₂e/ha)", "prob_vpl_sem_carbono": "P(VPL>0) sem carbono",
                      "prob_vpl_com_carbono": "P(VPL>0) com carbono"},
        "conclusao": ("**Resumo:** hoje, o crédito do biocarvão brasileiro é vendável no **{m}**, que viabiliza **{n} de "
                      "{tot}** municípios. O **SBCE** é o próximo passo ({ns} viáveis ao preço do artigo, US$ 96–144), "
                      "assim que a metodologia for credenciada. Para viabilizar metade dos municípios, o carbono precisa "
                      "valer cerca de **{p50}**."),
        "sem_perfis": "Arquivo perfis_bdsolos_0_20.csv não encontrado.",
    },
    "en": {
        "titulo": "Which market to sell biochar carbon in — and how far it can go",
        "intro": ("Same soil, crop and biochar (sidebar); only the market where the credit is sold changes. The "
                  "analysis follows the GCB Bioenergy paper (Table 3 prices, Figure 1 criteria, Figure 3 SBCE "
                  "timeline), with updated rules and prices for each market."),
        "filtros": "**Scenario and municipalities analysed**",
        "cenario": "Scenario",
        "cen_nomes": {"S4": "S4 · Unfertilised land, green-residue biochar (paper, recommended)",
                      "S2": "S2 · Unfertilised land, wood biochar",
                      "S3": "S3 · Unfertilised land, sewage-sludge biochar",
                      "S5": "S5 · Unfertilised land, green residue, 1 t/ha",
                      "S1": "S1 · Fully fertilised cropland, wood biochar",
                      "barra": "Sidebar (all advanced-mode parameters)"},
        "zero": ("**No municipality is viable in this scenario.** On already-fertilised cropland, biochar barely "
                 "raises yield (in the paper, scenario S1 also gave zero) and not even the highest carbon price pays "
                 "for the operation. Biochar becomes viable on **unfertilised or degraded land** (scenarios S4 and "
                 "S5): choose one of them above. The highest chance found here was {p}%."),
        "estados": "States", "minp": "Minimum profiles per municipality", "limiar": "Viability threshold P(NPV>0)",
        "nsim": "Simulations per municipality",
        "nota_nsim": "Use at least 10,000 simulations so the number of viable municipalities does not change between runs.",
        "a": "1. Where Brazilian credits can be sold",
        "legenda": [("hoje", "Can sell today from Brazil"), ("futuro", "Possible in the future or conditional"),
                    ("fora", "Out of reach for projects in Brazil")],
        "cartao": {"hipotese": "scenario assumption", "preco": "Price", "limite": "Limit", "quando": "When", "viaveis": "Viable municipalities",
                   "de": "of", "aceita": "Biochar"},
        "v": "2. Viable municipalities in each scenario",
        "v_intro": ("How many municipalities are viable for each combination of paper scenario and carbon market. "
                    "Choose a scenario and a market to see which ones on the map and in the list."),
        "v_cen": {"S4": "S4 · unfertilised, green residue", "S5": "S5 · unfertilised, green residue 1 t/ha",
                  "S2": "S2 · unfertilised, wood", "S3": "S3 · unfertilised, sludge",
                  "S1": "S1 · fertilised cropland, wood"},
        "v_cen_curto": {"S4": "S4", "S5": "S5", "S2": "S2", "S3": "S3", "S1": "S1"},
        "v_matriz": "**Viable municipalities by scenario and market** (of {tot})",
        "v_eixo_c": "Scenario", "v_eixo_m": "Market", "v_val": "Viable municipalities",
        "v_sel_c": "Scenario", "v_sel_m": "Market",
        "v_k1": "Viable municipalities", "v_k2": "Of total analysed", "v_k3": "Average credit of viable",
        "v_lista": "**Viable municipalities — {c} · {m}**",
        "v_pres": "**In which scenarios each municipality is viable** ({m} market)",
        "v_pres_n": "Viable scenarios", "v_nenhum": "No viable municipality in this combination.",
        "v_calc": "Compute the 5 scenarios for these filters", "v_lento": ("Ready-made results cover PR and SC with at "
                  "least 3 profiles. For other filters, click to compute (2,000 simulations per municipality; may take "
                  "a few minutes)."),
        "v_fonte": "Pre-computed results with {n} simulations per municipality.",
        "v_cols": {"uf": "State", "municipio": "Municipality", "prob_vpl_com_carbono": "Chance of paying off",
                   "aumento_pct_ano1": "Year-1 increase (%)", "credito_tco2e_ha": "Credit (tCO₂e/ha)",
                   "fonte_solo": "Soil data source"},
        "b": "3. From what price the operation becomes viable",
        "b_intro": "The line shows how many municipalities are viable at each carbon price; the bars below show where "
                   "each market's price sits. Where a market's band meets the upper part of the curve, it makes "
                   "biochar viable.",
        "eixo_x": "Carbon price (US$/tCO₂e)", "eixo_y": "Viable municipalities", "mercado": "Market",
        "status": "Access", "st_nome": {"hoje": "today", "futuro": "future", "fora": "out of reach"},
        "limiares": "**Minimum carbon price to make viable**",
        "pct": "{p}% of municipalities", "nunca": "not reached up to US$ 250",
        "dentro": "Markets in this range: {m}", "nenhum": "no current market",
        "sem_c": "**Without carbon:** {n} of {tot} municipalities are already viable from the yield gain alone.",
        "c": "4. How far and when each market opens",
        "c_intro": "Each market's ceiling (use limit) and timeline. Today the route is certified voluntary; the SBCE "
                   "and JCM come next; the EU only from 2036.",
        "c_col": {"mercado": "Market", "status": "Access from Brazil", "quando": "When", "como": "How and how far",
                  "limite": "Use limit"},
        "d": "5. Does the biochar pass certification?",
        "d_intro": "Criteria of the standards compared in the paper (Figure 1; limits from Lin et al., 2025). Puro and "
                   "CRCF require H/Corg < 0.7, in line with EBC.",
        "d_seu": "Yours (sidebar)", "t_verde": "Green residue", "t_lenhoso": "Wood", "t_lodo": "Sewage sludge", "padrao": "Standard", "criterio": "Criteria",
        "e": "6. Details",
        "regras": "Rules, prices and sources of each market (update prices before publishing)",
        "artigo": "Viable prices reported in the paper (Table 3)",
        "art_col": {"pais": "Country", "ets": "Market", "preco": "Viable price", "desafio": "Challenge"},
        "sel": "Market to list municipalities", "top": "Viable municipalities in the selected market",
        "tab": {"mercado": "Market", "tipo": "Type", "biocarvao": "Biochar accepted?", "limite": "Use limit",
                "preco_usd": "Price (US$/t)", "fonte_preco": "Price source", "situacao": "Status"},
        "rank_cols": {"uf": "State", "municipio": "Municipality", "aumento_pct_ano1": "Year-1 increase (%)",
                      "credito_tco2e_ha": "Credit (tCO₂e/ha)", "prob_vpl_sem_carbono": "P(NPV>0) without carbon",
                      "prob_vpl_com_carbono": "P(NPV>0) with carbon"},
        "conclusao": ("**Summary:** today, Brazilian biochar credits can be sold in the **{m}**, which makes **{n} of "
                      "{tot}** municipalities viable. The **SBCE** is the next step ({ns} viable at the paper's price, "
                      "US$ 96–144) once the methodology is accredited. To make half of the municipalities viable, carbon "
                      "must be worth about **{p50}**."),
        "sem_perfis": "File perfis_bdsolos_0_20.csv not found.",
    },
}


def _curva(cenario, perfis, ufs, min_perfis, n, limiar, precos):
    c = copy.deepcopy(cenario)
    linhas = []
    for pr in precos:
        c.carbono.preco_min_usd_t = c.carbono.preco_max_usd_t = float(pr)
        r = avaliar_municipios(c, perfis, ufs=ufs, min_perfis=min_perfis, n_simulacoes=n)
        linhas.append({"preco": pr, "viaveis": int((r.prob_vpl_com_carbono >= limiar).sum())})
    return pd.DataFrame(linhas)


def preco_para(cv: pd.DataFrame, alvo: float) -> float | None:
    """Menor preço (interpolado) em que o número de viáveis atinge `alvo`."""
    cv = cv.sort_values("preco")
    x, y = cv.preco.to_numpy(float), cv.viaveis.to_numpy(float)
    if y.max() < alvo:
        return None
    i = int(np.argmax(y >= alvo))
    if i == 0:
        return float(x[0])
    x0, x1, y0, y1 = x[i - 1], x[i], y[i - 1], y[i]
    return float(x0 + (alvo - y0) * (x1 - x0) / (y1 - y0)) if y1 > y0 else float(x1)


def _cartao(k: str, res_k: dict, tot: int, t: dict, lang: str) -> str:
    m, a = MERCADOS[k], ACESSO[k]
    cor, fundo = COR_STATUS[a["status"]], FUNDO_STATUS[a["status"]]
    nome = m["nome_pt" if lang == "pt" else "nome_en"]
    ct = t["cartao"]
    n = int(res_k.get("viaveis", 0))
    barra = f'<div class="bc-barra"><div style="width:{100 * n / max(tot, 1):.0f}%;background:{cor}"></div></div>'
    return (f'<div class="bc-card" style="border-top:6px solid {cor};background:{fundo}">'
            f'<div style="font-weight:700;color:{estilo.VERDE_ESCURO};font-size:.98rem;min-height:2.6em">{nome}</div>'
            f'<div style="font-size:.84rem;color:#374151;margin:6px 0">'
            f'<b>{ct["quando"]}:</b> {a["quando_" + lang]}<br/>'
            f'<b>{ct["preco"]}:</b> US$ {m["preco_min"]:.0f}–{m["preco_max"]:.0f}/t'
            f'{" (" + ct["hipotese"] + ")" if k == "SBCE" else ""}<br/>'
            f'<b>{ct["aceita"]}:</b> {m["biocarvao_" + lang]}<br/>'
            f'<b>{ct["limite"]}:</b> {m["limite_" + lang]}</div>'
            f'<div style="font-size:.84rem;margin-top:8px"><b>{ct["viaveis"]}:</b> {n} {ct["de"]} {tot}</div>{barra}'
            f'<div style="font-size:.8rem;color:#4B5563;margin-top:8px">{a["como_" + lang]}</div></div>')


def _calendario(lang: str) -> str:
    itens = ""
    for ano, k, tp, te in CALENDARIO:
        cor = COR_STATUS[ACESSO[k]["status"]]
        itens += (f'<div style="flex:1;min-width:130px;position:relative;padding-top:22px">'
                  f'<div style="position:absolute;top:4px;left:0;width:14px;height:14px;border-radius:50%;'
                  f'background:{cor};border:3px solid #fff;box-shadow:0 0 0 1px {cor}"></div>'
                  f'<div style="font-weight:700;color:{estilo.VERDE_ESCURO}">{ano}</div>'
                  f'<div style="font-size:.82rem;color:#374151;padding-right:10px">{tp if lang == "pt" else te}</div></div>')
    return (f'<div class="bc-card" style="height:auto"><div style="position:relative">'
            f'<div style="position:absolute;top:10px;left:0;right:0;height:3px;background:#DCE5DC"></div>'
            f'<div style="display:flex;gap:6px;flex-wrap:wrap;position:relative">{itens}</div></div></div>')


def _grafico_precos(st, cv: pd.DataFrame, t: dict, lang: str, tot: int):
    nome = "nome_pt" if lang == "pt" else "nome_en"
    bandas = pd.DataFrame([{
        t["mercado"]: MERCADOS[k][nome].split(" (")[0].split(" — ")[0], "ini": MERCADOS[k]["preco_min"],
        "fim": MERCADOS[k]["preco_max"], t["status"]: t["st_nome"][ACESSO[k]["status"]]} for k in ORDEM])
    curva = cv.rename(columns={"preco": t["eixo_x"], "viaveis": t["eixo_y"]})
    try:
        import altair as alt
        dom = [t["st_nome"][s] for s in ("hoje", "futuro", "fora")]
        cores = alt.Scale(domain=dom, range=[estilo.VERDE, estilo.AMARELO, estilo.VERMELHO])
        x = alt.X(f"{t['eixo_x']}:Q", scale=alt.Scale(domain=[0, 250]), title=t["eixo_x"])
        sup = alt.Chart(curva).mark_area(line={"color": estilo.VERDE}, color=estilo.VERDE, opacity=0.25,
                                         point={"color": estilo.VERDE}).encode(
            x=x, y=alt.Y(f"{t['eixo_y']}:Q", title=t["eixo_y"], scale=alt.Scale(domain=[0, max(tot, 1)])),
            tooltip=[t["eixo_x"], t["eixo_y"]]).properties(height=280)
        regua = alt.Chart(pd.DataFrame({"y": [tot / 2]})).mark_rule(strokeDash=[4, 4], color="#6B7280").encode(y="y:Q")
        inf = alt.Chart(bandas).mark_bar(height=16, cornerRadius=4).encode(
            x=alt.X("ini:Q", scale=alt.Scale(domain=[0, 250]), title=t["eixo_x"]), x2="fim:Q",
            y=alt.Y(f"{t['mercado']}:N", sort=None, title=None),
            color=alt.Color(f"{t['status']}:N", scale=cores, legend=alt.Legend(orient="bottom")),
            tooltip=[t["mercado"], "ini", "fim", t["status"]]).properties(height=190)
        st.altair_chart(alt.vconcat(sup + regua, inf).resolve_scale(x="shared"), width="stretch")
    except Exception:
        st.area_chart(curva.set_index(t["eixo_x"]), color=estilo.VERDE)
        st.dataframe(bandas, hide_index=True, width="stretch")


def _calcular_cenarios(perfis, ufs, minp, nsim) -> pd.DataFrame:
    partes = []
    for k in ORDEM_CEN:
        adub, bio, dose = CENARIOS[k]
        c = montar_cenario("soja", adub, bio, n_simulacoes=nsim)
        c.biocarvao.dose_t_ha = dose
        _, rankings = comparar_mercados(c, perfis, ufs=ufs, min_perfis=minp, n_simulacoes=nsim)
        for mk, r in rankings.items():
            partes.append(r.assign(cenario=k, mercado=mk))
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()


def _heatmap(st, mat: pd.DataFrame, t: dict, lang: str, tot: int):
    curto = CURTO[lang]
    d = mat.copy()
    d[t["v_eixo_m"]] = d.mercado.map(curto)
    d[t["v_eixo_c"]] = d.cenario.map(t["v_cen"])
    d[t["v_val"]] = d.viaveis
    try:
        import altair as alt
        y = alt.Y(f"{t['v_eixo_c']}:N", sort=[t["v_cen"][k] for k in ORDEM_CEN], title=None)
        x = alt.X(f"{t['v_eixo_m']}:N", sort=[curto[k] for k in ORDEM + ["NENHUM"]], title=None,
                  axis=alt.Axis(orient="top", labelAngle=0))
        base = alt.Chart(d).encode(x=x, y=y)
        ret = base.mark_rect(cornerRadius=4, stroke="#FFFFFF", strokeWidth=2).encode(
            color=alt.Color(f"{t['v_val']}:Q", scale=alt.Scale(domain=[0, max(tot, 1)], range=["#F3F4F1", estilo.VERDE]),
                            legend=None), tooltip=[t["v_eixo_c"], t["v_eixo_m"], t["v_val"]])
        txt = base.mark_text(fontSize=15, fontWeight="bold").encode(
            text=f"{t['v_val']}:Q",
            color=alt.condition(f"datum['{t['v_val']}'] > {tot * 0.45}", alt.value("#FFFFFF"), alt.value("#1F2A24")))
        st.altair_chart((ret + txt).properties(height=260), width="stretch")
    except Exception:
        piv = d.pivot(index=t["v_eixo_c"], columns=t["v_eixo_m"], values=t["v_val"])
        st.dataframe(piv, width="stretch")


def render_cenarios(st, perfis, ufs, minp, limiar, t: dict, lang: str):
    st.markdown(f"### {t['v']}")
    st.caption(t["v_intro"])
    usar_sg = bool(getattr(bdsolos, "USAR_SOILGRIDS", False))

    @st.cache_data(show_spinner=False)
    def _pre():
        return pd.read_csv(ARQ_CENARIOS) if ARQ_CENARIOS.exists() else None

    pre = _pre()
    pronto = pre is not None and set(ufs) == {"PR", "SC"} and minp == 3
    if pronto:
        dados = pre if usar_sg else pre[pre.get("n_estimados", 0) == 0]
        st.caption(t["v_fonte"].format(n=int(pre.nsim.iloc[0]) if "nsim" in pre else 10000))
    else:
        st.info(t["v_lento"])
        chave = ("mk_cen_calc", tuple(ufs), minp, usar_sg)
        if st.button(t["v_calc"], key="mk_cen_btn"):
            @st.cache_data(show_spinner="…")
            def _calc(ufs, minp, usar_sg):
                return _calcular_cenarios(perfis, ufs, minp, 2000)
            st.session_state[str(chave)] = _calc(tuple(ufs), minp, usar_sg)
        dados = st.session_state.get(str(chave))
        if dados is None:
            return
    if dados.empty:
        st.info(t["v_nenhum"])
        return
    tot = int(dados[(dados.cenario == dados.cenario.iloc[0]) & (dados.mercado == dados.mercado.iloc[0])].shape[0])
    mat = (dados.assign(ok=dados.prob_vpl_com_carbono >= limiar)
           .groupby(["cenario", "mercado"]).ok.sum().astype(int).rename("viaveis").reset_index())
    st.markdown(t["v_matriz"].format(tot=tot))
    _heatmap(st, mat, t, lang, tot)

    with st.container(border=True):
        a1, a2 = st.columns([1, 1.4])
        with a1:
            cen = estilo.segmento(st, t["v_sel_c"], ORDEM_CEN, format_func=lambda k: t["v_cen_curto"][k],
                                  key="mk_v_cen")
            st.caption(t["v_cen"][cen])
        with a2:
            mk = estilo.segmento(st, t["v_sel_m"], ORDEM + ["NENHUM"], format_func=lambda k: CURTO[lang][k],
                                 key="mk_v_mk")
        sel = dados[(dados.cenario == cen) & (dados.mercado == mk)].copy()
        via = sel[sel.prob_vpl_com_carbono >= limiar].sort_values("prob_vpl_com_carbono", ascending=False)
        k1, k2, k3 = st.columns(3)
        k1.metric(t["v_k1"], len(via))
        k2.metric(t["v_k2"], f"{100 * len(via) / max(len(sel), 1):.0f}%")
        k3.metric(t["v_k3"], f"{via.credito_tco2e_ha.mean():.1f} tCO₂e/ha" if len(via) else "—")
        from aba_brasil import _mapa
        _mapa(st, sel.dropna(subset=["lat", "lon"]), limiar, lang)
        st.markdown(t["v_lista"].format(c=t["v_cen"][cen], m=CURTO[lang][mk]))
        if via.empty:
            st.info(t["v_nenhum"])
        else:
            cols = [c for c in t["v_cols"] if c in via]
            cfg = {}
            if hasattr(st, "column_config"):
                cc = st.column_config
                cfg = {t["v_cols"]["prob_vpl_com_carbono"]: cc.ProgressColumn(
                    t["v_cols"]["prob_vpl_com_carbono"], min_value=0, max_value=1, format="percent")}
            st.dataframe(via[cols].round(2).rename(columns=t["v_cols"]), hide_index=True, width="stretch",
                         column_config=cfg)

    st.markdown(t["v_pres"].format(m=CURTO[lang][mk]))
    pm = dados[dados.mercado == mk].pivot_table(index=["uf", "municipio"], columns="cenario",
                                                values="prob_vpl_com_carbono", aggfunc="first")
    pm = pm[[c for c in ORDEM_CEN if c in pm]]
    n_ok = (pm >= limiar).sum(axis=1)
    pres = pm.apply(lambda col: [("✅ " if v >= limiar else "· ") + f"{100 * v:.0f}%" if pd.notna(v) else "—"
                                 for v in col])
    pres.columns = [t["v_cen_curto"][c] for c in pres.columns]
    pres.insert(0, t["v_pres_n"], n_ok)
    pres = pres[n_ok > 0].sort_values(t["v_pres_n"], ascending=False).reset_index()
    pres = pres.rename(columns={"uf": t["v_cols"]["uf"], "municipio": t["v_cols"]["municipio"]})
    if pres.empty:
        st.info(t["v_nenhum"])
    else:
        st.dataframe(pres, hide_index=True, width="stretch")


def _elegibilidade(cenario, t: dict, tx: dict) -> pd.DataFrame:
    curto = {"verde": t["t_verde"], "lenhoso": t["t_lenhoso"], "lodo": t["t_lodo"]}
    tipos = {curto.get(k, tx[k]): PRESETS_BIOCARVAO[v] for k, v in BIOCARVOES.items()}
    bc = cenario.biocarvao
    tipos[t["d_seu"]] = {"c_org_frac": bc.c_org_frac, "h_c_org": bc.h_c_org, "o_c_org": bc.o_c_org}
    linhas = []
    for p, lim in PADROES.items():
        if p == "personalizado":
            continue
        linha = {t["padrao"]: p, t["criterio"]: lim["nota"]}
        for nome_t, pr in tipos.items():
            ok, motivos = checar_padrao(pr["c_org_frac"], pr["h_c_org"], pr["o_c_org"], p)
            linha[nome_t] = "✅" if ok else "❌ " + "; ".join(motivos)
        linhas.append(linha)
    return pd.DataFrame(linhas)


def render_mercados(st, cenario, perfis, lang: str = "pt"):
    t, tx = T[lang], TXT[lang]
    nome = "nome_en" if lang == "en" else "nome_pt"
    st.subheader(t["titulo"])
    st.markdown(t["intro"])
    if perfis is None:
        st.warning(t["sem_perfis"])
        return

    with st.container(border=True):
        st.markdown(t["filtros"])
        cen_k = st.selectbox(t["cenario"], list(CENARIOS), format_func=lambda k: t["cen_nomes"][k], key="mk_cen")
        if CENARIOS[cen_k] is not None:
            adub, bio, dose = CENARIOS[cen_k]
            cenario = montar_cenario("soja", adub, bio, n_simulacoes=cenario.simulacao.n_simulacoes)
            cenario.biocarvao.dose_t_ha = dose
        c1, c2, c3, c4 = st.columns(4)
        ufs = tuple(c1.multiselect(t["estados"], sorted(perfis.uf.dropna().unique()), default=["PR", "SC"],
                                   key="mk_0"))
        minp = c2.slider(t["minp"], 1, 20, 3, key="mk_1")
        limiar = c3.slider(t["limiar"], 0.5, 0.95, 0.70, 0.05, key="mk_2")
        nsim = c4.select_slider(t["nsim"], [2000, 5000, 10000, 20000], 10000, key="mk_3")
        st.caption(t["nota_nsim"])
    if not ufs:
        return

    @st.cache_data(show_spinner="...")
    def _comparar(_cen, cen_dict, ufs, minp, nsim, limiar):
        return comparar_mercados(_cen, perfis, ufs=ufs, min_perfis=minp, n_simulacoes=nsim, limiar=limiar)

    @st.cache_data(show_spinner="...")
    def _curva_c(_cen, cen_dict, ufs, minp, nsim, limiar):
        return _curva(_cen, perfis, ufs, minp, nsim, limiar, list(range(0, 251, 10)))

    resumo, rankings = _comparar(cenario, cenario.to_dict(), ufs, minp, nsim, limiar)
    tot = int(resumo.n_municipios.iloc[0]) if len(resumo) else 0
    por = {r.chave: r._asdict() for r in resumo.itertuples(index=False)}
    cv = _curva_c(cenario, cenario.to_dict(), ufs, minp, min(nsim, 5000), limiar)

    # 1. cartões
    st.markdown(f"### {t['a']}")
    st.markdown(estilo.legenda([(COR_STATUS[s], r) for s, r in t["legenda"]]), unsafe_allow_html=True)
    for linha in (ORDEM[:3], ORDEM[3:]):
        for col, k in zip(st.columns(3), linha):
            col.markdown(_cartao(k, por.get(k, {}), tot, t, lang), unsafe_allow_html=True)
        st.write("")
    if tot and all(int(v.get("viaveis", 0)) == 0 for v in por.values()):
        p_max = max(float(v.get("p_mediana", 0)) for v in por.values())
        pmax_mun = max(float(rk.prob_vpl_com_carbono.max()) for rk in rankings.values() if len(rk)) if rankings else p_max
        st.warning(t["zero"].format(p=f"{100 * pmax_mun:.0f}"))
    n_sem = int(por.get("NENHUM", {}).get("viaveis", 0))
    st.markdown(t["sem_c"].format(n=n_sem, tot=tot))

    # 2. viáveis por cenário
    render_cenarios(st, perfis, ufs, minp, limiar, t, lang)

    # 2. preço necessário
    st.markdown(f"### {t['b']}")
    st.caption(t["b_intro"])
    _grafico_precos(st, cv, t, lang, tot)
    st.markdown(t["limiares"])
    precos_alvo = {}
    for col, pct in zip(st.columns(3), (25, 50, 75)):
        pr = preco_para(cv, tot * pct / 100) if tot else None
        precos_alvo[pct] = pr
        dentro = [MERCADOS[k][nome].split(" (")[0].split(" — ")[0] for k in ORDEM
                  if pr is not None and MERCADOS[k]["preco_max"] >= pr]
        col.metric(t["pct"].format(p=pct), f"US$ {pr:.0f}/t" if pr is not None else t["nunca"])
        col.caption(t["dentro"].format(m=", ".join(dentro) if dentro else t["nenhum"]))

    # 3. até onde e quando
    st.markdown(f"### {t['c']}")
    st.caption(t["c_intro"])
    st.markdown(_calendario(lang), unsafe_allow_html=True)
    cc = t["c_col"]
    tab_lim = pd.DataFrame({
        cc["mercado"]: [MERCADOS[k][nome] for k in ORDEM],
        cc["status"]: [{"hoje": "🟢", "futuro": "🟡", "fora": "🔴"}[ACESSO[k]["status"]] + " "
                       + t["st_nome"][ACESSO[k]["status"]] for k in ORDEM],
        cc["quando"]: [ACESSO[k]["quando_" + lang] for k in ORDEM],
        cc["limite"]: [MERCADOS[k]["limite_" + lang] for k in ORDEM],
        cc["como"]: [ACESSO[k]["como_" + lang] for k in ORDEM],
    })
    cfg = {cc["como"]: st.column_config.TextColumn(cc["como"], width="large")} if hasattr(st, "column_config") else {}
    st.dataframe(tab_lim, hide_index=True, width="stretch", column_config=cfg)

    # 4. certificação
    st.markdown(f"### {t['d']}")
    st.caption(t["d_intro"])
    st.dataframe(_elegibilidade(cenario, t, tx), hide_index=True, width="stretch")

    # resumo
    hoje = [k for k in ORDEM if ACESSO[k]["status"] == "hoje"]
    if hoje and tot:
        k0 = max(hoje, key=lambda k: por.get(k, {}).get("viaveis", 0))
        p50 = precos_alvo.get(50)
        st.markdown(estilo.cartao_semaforo(
            "verde", MERCADOS[k0][nome],
            t["conclusao"].format(m=MERCADOS[k0][nome], n=int(por.get(k0, {}).get("viaveis", 0)), tot=tot,
                                  ns=int(por.get("SBCE", {}).get("viaveis", 0)),
                                  p50=f"US$ {p50:.0f}/t" if p50 is not None else t["nunca"]).replace("**", "")),
            unsafe_allow_html=True)

    # 5. detalhes
    st.markdown(f"### {t['e']}")
    with st.expander(t["regras"], expanded=False):
        st.dataframe(tabela_mercados(lang).rename(columns=t["tab"]), hide_index=True, width="stretch")
    with st.expander(t["artigo"], expanded=False):
        ac = t["art_col"]
        art = pd.DataFrame([{ac["pais"]: x["pais"], ac["ets"]: x["ets"], ac["preco"]: f"{x['preco']} {x['moeda']}/t",
                             ac["desafio"]: x["desafio"] if lang == "pt" else DESAFIO_EN.get(x["desafio"], x["desafio"])}
                            for x in PRECOS_VIAVEIS_ETS])
        st.dataframe(art, hide_index=True, width="stretch")
    k_sel = st.selectbox(t["sel"], [k for k in ORDEM + ["NENHUM"] if k in rankings],
                         format_func=lambda k: MERCADOS[k][nome], key="mk_4")
    r = rankings[k_sel]
    v = r[r.prob_vpl_com_carbono >= limiar].sort_values("prob_vpl_com_carbono", ascending=False)
    st.markdown(f"**{t['top']}**: {len(v)}")
    cols = list(t["rank_cols"])
    st.dataframe(v[cols].round(3).rename(columns=t["rank_cols"]), hide_index=True, width="stretch")


def render_mercados_en(st, cenario, perfis, lang: str = "en"):
    render_mercados(st, cenario, perfis, "en")
