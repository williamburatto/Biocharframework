"""
Aba "Carbono e certificação": balanço de carbono por tonelada (do resíduo ao crédito) e árvore de decisão com
critérios auditáveis (fonte, versão e item) para saber se um projeto de biocarvão pode gerar crédito e por qual
rota. Textos em PT e EN ficam aqui para não alterar os índices do gerador do app em inglês.
"""

from __future__ import annotations

import json
from dataclasses import replace

import pandas as pd

import arvore_decisao as ad
import balanco_carbono as bc
import estilo
from mercados import MERCADOS

ROTULO_CARBONO = "Carbono e certificação"
ROTULO_CARBONO_EN = "Carbon and certification"

# Presets: valores típicos (hipóteses) + C orgânico do IPCC 2019 Tab. 4Ap.1 (pirólise), exceto o lodo (Chagas 2024)
PRESETS = {
    "arroz": dict(nome="Casca de arroz", c_residuo=0.38, rendimento=0.35, c_org=0.49, h_corg=0.45, o_corg=0.15,
                  temp_c=550.0),
    "eucalipto": dict(nome="Cavaco de eucalipto", c_residuo=0.48, rendimento=0.30, c_org=0.77, h_corg=0.35,
                      o_corg=0.10, temp_c=550.0),
    "palha": dict(nome="Palha (resíduo herbáceo)", c_residuo=0.42, rendimento=0.32, c_org=0.65, h_corg=0.40,
                  o_corg=0.15, temp_c=550.0),
    "lodo": dict(nome="Lodo de esgoto", c_residuo=0.25, rendimento=0.55, c_org=0.19, h_corg=1.10, o_corg=3.0,
                 temp_c=550.0),
}

T = {
    "pt": {
        "titulo": "Carbono e certificação: do resíduo ao crédito",
        "intro": ("Calcula quanto CO₂ cada tonelada de resíduo e de biocarvão remove de fato (descontando o carbono "
                  "perdido na pirólise, a parte que não dura 100 anos e as emissões do processo) e verifica, etapa "
                  "por etapa, se o projeto pode gerar crédito e por qual rota. Cada critério traz a fonte, a versão e "
                  "o item da norma."),
        "preset": "Matéria-prima", "presets": {"arroz": "Casca de arroz", "eucalipto": "Cavaco de eucalipto",
                                               "palha": "Palha", "lodo": "Lodo de esgoto"},
        "rota": "Rota de crédito", "rotas": {"Puro": "Puro (CORC200+)", "VM0044": "Verra VM0044", "CRCF": "UE CRCF",
                                             "SBCE": "SBCE (CRVE)"},
        "dados": "Dados do resíduo, da pirólise e do biocarvão (laudo)",
        "c_residuo": "C no resíduo seco (%)", "rendimento": "Rendimento em biocarvão (%)", "c_org": "C orgânico no biocarvão (%)",
        "h_corg": "H/Corg (molar)", "o_corg": "O/Corg (molar)", "temp": "Temperatura de pirólise (°C)",
        "alta": "Gases da pirólise queimados (alta tecnologia)", "monit": "Temperatura monitorada continuamente",
        "fossil": "Carbono não biogênico (%)", "radio": "Teste de radiocarbono feito",
        "lab": "Laudos de contaminantes (deixe em branco se ainda não tem)", "hap": "Soma de 16 HAP (g/t MS)",
        "proc": "Emissões do processo e logística", "kwh": "Eletricidade (kWh/t resíduo)", "fe": "Fator da rede (tCO₂/MWh)",
        "km_res": "Resíduo até a usina (km)", "km_bc": "Biocarvão até a lavoura (km)", "partida": "Diesel de partida (L/t biocarvão)",
        "aplic": "Diesel na aplicação (L/t biocarvão)", "desc": "Desconto de incerteza (%)",
        "uso": "Uso e registro", "solo": "Aplicação em solo de lavoura/pastagem", "um_ano": "Uso em até 1 ano",
        "coord": "Coordenadas das áreas registradas", "dose": "Dose acumulada (t/ha)",
        "escala": "Resíduo processado por ano (t seca)",
        "veredito": "Resultado da árvore de decisão",
        "k1": "Remoção líquida", "k2": "por t de resíduo", "k3": "Rendimento de carbono", "k4": "F_perm (100 anos)",
        "k5": "Crédito por ano", "k6": "Receita bruta de carbono",
        "cascata": "**Balanço de carbono** — de todo o carbono da biomassa ao crédito",
        "base": "Base", "base_res": "por t de resíduo seco", "base_bc": "por t de biocarvão",
        "itens": {"c_biomassa": "C da biomassa", "c_biocarvao": "C no biocarvão", "perda_pirolise": "Perdido na pirólise (gases, bio-óleo)",
                  "nao_duravel": "Não durável em 100 anos", "eletricidade": "Eletricidade", "partida": "Combustível de partida",
                  "ch4_conversao": "CH₄ da conversão", "transporte": "Transporte", "aplicacao": "Aplicação",
                  "desconto": "Desconto de incerteza", "liquida": "Remoção líquida"},
        "eixo": "tCO₂e", "arvore": "**Árvore de decisão** — critérios por etapa",
        "res": {"ok": "✅ atende", "falha": "❌ reprova", "falta": "⚠️ falta dado/regra", "na": "➖ não se aplica",
                "pendente": "⏳ etapa futura"},
        "obrig": "obrigatório", "indic": "indicativo",
        "tabela": "Tabela auditável dos critérios (fonte, versão e item)",
        "col": {"etapa": "Etapa", "camada": "Camada", "criterio": "Critério", "resultado": "Resultado",
                "tipo": "Tipo", "fonte": "Fonte (versão e item)", "acao": "O que fazer"},
        "baixar": "Baixar o exemplo trabalhado (JSON)",
        "nota": ("Valores de partida: C do resíduo, rendimento e H/Corg são hipóteses típicas; o C orgânico do "
                 "biocarvão segue o IPCC 2019 (Tab. 4Ap.1). F_perm por temperatura (IPCC 2019 Tab. 4Ap.2 = VM0044 "
                 "v1.2 Tab. 3). Linha de base zero e transporte sempre contado (conservador). Confira cada critério "
                 "na versão vigente da norma antes de usar."),
        "preco": "Preço do crédito (US$/t)",
    },
    "en": {
        "titulo": "Carbon and certification: from residue to credit",
        "intro": ("Computes how much CO₂ each tonne of residue and of biochar actually removes (deducting carbon lost "
                  "in pyrolysis, the part that does not last 100 years and process emissions) and checks, step by step, "
                  "whether the project can earn credits and by which route. Each criterion shows the source, version "
                  "and provision of the standard."),
        "preset": "Feedstock", "presets": {"arroz": "Rice husk", "eucalipto": "Eucalyptus chips", "palha": "Straw",
                                           "lodo": "Sewage sludge"},
        "rota": "Crediting route", "rotas": {"Puro": "Puro (CORC200+)", "VM0044": "Verra VM0044", "CRCF": "EU CRCF",
                                             "SBCE": "SBCE (CRVE)"},
        "dados": "Residue, pyrolysis and biochar data (lab report)",
        "c_residuo": "C in dry residue (%)", "rendimento": "Biochar yield (%)", "c_org": "Organic C in biochar (%)",
        "h_corg": "H/Corg (molar)", "o_corg": "O/Corg (molar)", "temp": "Pyrolysis temperature (°C)",
        "alta": "Pyrolysis gases combusted (high technology)", "monit": "Temperature continuously monitored",
        "fossil": "Non-biogenic carbon (%)", "radio": "Radiocarbon test done",
        "lab": "Contaminant lab reports (leave blank if not yet available)", "hap": "Sum of 16 PAH (g/t DM)",
        "proc": "Process and logistics emissions", "kwh": "Electricity (kWh/t residue)", "fe": "Grid factor (tCO₂/MWh)",
        "km_res": "Residue to plant (km)", "km_bc": "Biochar to field (km)", "partida": "Start-up diesel (L/t biochar)",
        "aplic": "Application diesel (L/t biochar)", "desc": "Uncertainty discount (%)",
        "uso": "Use and records", "solo": "Applied to cropland/grassland soil", "um_ano": "Used within 1 year",
        "coord": "Site coordinates recorded", "dose": "Cumulative dose (t/ha)",
        "escala": "Residue processed per year (dry t)",
        "veredito": "Decision tree result",
        "k1": "Net removal", "k2": "per t of residue", "k3": "Carbon yield", "k4": "F_perm (100 years)",
        "k5": "Credits per year", "k6": "Gross carbon revenue",
        "cascata": "**Carbon balance** — from all biomass carbon to the credit",
        "base": "Basis", "base_res": "per t of dry residue", "base_bc": "per t of biochar",
        "itens": {"c_biomassa": "Biomass C", "c_biocarvao": "C in biochar", "perda_pirolise": "Lost in pyrolysis (gas, bio-oil)",
                  "nao_duravel": "Not durable over 100 years", "eletricidade": "Electricity", "partida": "Start-up fuel",
                  "ch4_conversao": "Conversion CH₄", "transporte": "Transport", "aplicacao": "Application",
                  "desconto": "Uncertainty discount", "liquida": "Net removal"},
        "eixo": "tCO₂e", "arvore": "**Decision tree** — criteria by step",
        "res": {"ok": "✅ meets", "falha": "❌ fails", "falta": "⚠️ missing data/rule", "na": "➖ not applicable",
                "pendente": "⏳ future step"},
        "obrig": "mandatory", "indic": "indicative",
        "tabela": "Auditable criteria table (source, version and provision)",
        "col": {"etapa": "Step", "camada": "Layer", "criterio": "Criterion", "resultado": "Result",
                "tipo": "Type", "fonte": "Source (version and provision)", "acao": "What to do"},
        "baixar": "Download the worked example (JSON)",
        "nota": ("Starting values: residue C, yield and H/Corg are typical assumptions; biochar organic C follows IPCC "
                 "2019 (Table 4Ap.1). F_perm by temperature (IPCC 2019 Table 4Ap.2 = VM0044 v1.2 Table 3). Zero "
                 "baseline and transport always counted (conservative). Check each criterion against the current "
                 "version of the standard before use."),
        "preco": "Credit price (US$/t)",
    },
}

COR_RES = {"ok": estilo.VERDE, "falha": estilo.VERMELHO, "falta": estilo.AMARELO, "na": "#9CA3AF", "pendente": "#6B7280"}


def _cascata_chart(st, itens, t, unidade):
    nomes, vals = [], []
    for k, v in itens:
        nomes.append(t["itens"][k])
        vals.append(v)
    total = sum(vals)
    ini, fim, tipo = [], [], []
    acc = 0.0
    for i, v in enumerate(vals):
        if i == 0:
            ini.append(0.0), fim.append(v), tipo.append("total")
            acc = v
        else:
            ini.append(acc), fim.append(acc + v), tipo.append("perda")
            acc += v
    nomes.append(t["itens"]["liquida"]), ini.append(0.0), fim.append(total), tipo.append("liquida")
    d = pd.DataFrame({"item": nomes, "ini": ini, "fim": fim, "tipo": tipo,
                      "valor": [round(b - a, 3) for a, b in zip(ini, fim)]})
    try:
        import altair as alt
        cores = alt.Scale(domain=["total", "perda", "liquida"], range=["#9CA3AF", estilo.VERMELHO, estilo.VERDE])
        barras = alt.Chart(d).mark_bar(size=34, cornerRadius=3).encode(
            x=alt.X("item:N", sort=None, title=None, axis=alt.Axis(labelAngle=-30, labelLimit=160)),
            y=alt.Y("ini:Q", title=f"{t['eixo']} {unidade}"), y2="fim:Q",
            color=alt.Color("tipo:N", scale=cores, legend=None), tooltip=["item", "valor"])
        rot = alt.Chart(d).mark_text(dy=-8, fontSize=11).encode(
            x=alt.X("item:N", sort=None), y=alt.Y("fim:Q"), text=alt.Text("valor:Q", format=".3f"))
        st.altair_chart((barras + rot).properties(height=340), width="stretch")
    except Exception:
        st.bar_chart(d.set_index("item")[["valor"]])


def _stepper(res: dict, t: dict, lang: str) -> str:
    etapas = ad.ETAPAS[lang]
    html = ""
    for i, nome in enumerate(etapas):
        vs = [x for x in res["verificacoes"] if x["etapa"] == i]
        if not vs:
            continue
        estados = {x["resultado"] for x in vs}
        cor = (COR_RES["falha"] if "falha" in estados else COR_RES["falta"] if "falta" in estados
               else COR_RES["pendente"] if estados <= {"pendente", "na"} and "pendente" in estados else COR_RES["ok"])
        itens = "".join(
            f'<div style="font-size:.86rem;margin:3px 0">{t["res"][x["resultado"]].split(" ")[0]} {x["criterio"]}'
            f'<span style="color:#6B7280;font-size:.78rem"> · {t["obrig"] if x["obrigatorio"] else t["indic"]}</span>'
            + (f'<div style="color:{estilo.VERMELHO if x["resultado"] == "falha" else "#92400E"};font-size:.8rem;'
               f'margin-left:22px">→ {x["acao"]}</div>' if x["acao"] else "") + "</div>" for x in vs)
        html += (f'<div style="display:flex;gap:12px;margin-bottom:10px">'
                 f'<div style="flex:none;width:14px;display:flex;flex-direction:column;align-items:center">'
                 f'<div style="width:14px;height:14px;border-radius:50%;background:{cor};margin-top:4px"></div>'
                 f'<div style="flex:1;width:2px;background:#DCE5DC"></div></div>'
                 f'<div style="flex:1"><div style="font-weight:700;color:{estilo.VERDE_ESCURO}">{nome}</div>{itens}</div></div>')
    return f'<div class="bc-card" style="height:auto">{html}</div>'


def render_carbono(st, lang: str = "pt"):
    t = T[lang]
    st.subheader(t["titulo"])
    st.markdown(t["intro"])

    with st.container(border=True):
        a1, a2 = st.columns(2)
        with a1:
            pk = estilo.segmento(st, t["preset"], list(PRESETS), format_func=lambda k: t["presets"][k], key="cb_preset")
        with a2:
            rota = estilo.segmento(st, t["rota"], list(t["rotas"]), format_func=lambda k: t["rotas"][k], key="cb_rota")
        pr = PRESETS[pk]
        with st.expander(t["dados"], expanded=False):
            c1, c2, c3 = st.columns(3)
            c_res = c1.number_input(t["c_residuo"], 1.0, 70.0, 100 * pr["c_residuo"], 1.0, key=f"cb_cres_{pk}") / 100
            rend = c2.number_input(t["rendimento"], 5.0, 80.0, 100 * pr["rendimento"], 1.0, key=f"cb_rend_{pk}") / 100
            c_org = c3.number_input(t["c_org"], 1.0, 95.0, 100 * pr["c_org"], 1.0, key=f"cb_corg_{pk}") / 100
            d1, d2, d3 = st.columns(3)
            h_c = d1.number_input(t["h_corg"], 0.05, 2.0, pr["h_corg"], 0.05, key=f"cb_hc_{pk}")
            o_c = d2.number_input(t["o_corg"], 0.0, 5.0, pr["o_corg"], 0.05, key=f"cb_oc_{pk}")
            temp = d3.number_input(t["temp"], 200.0, 1000.0, pr["temp_c"], 10.0, key=f"cb_temp_{pk}")
            e1, e2, e3, e4 = st.columns(4)
            alta = e1.checkbox(t["alta"], True, key="cb_alta")
            monit = e2.checkbox(t["monit"], True, key="cb_monit")
            fossil = e3.number_input(t["fossil"], 0.0, 100.0, 0.0, 1.0, key=f"cb_fos_{pk}") / 100
            radio = e4.checkbox(t["radio"], False, key="cb_radio")
        with st.expander(t["lab"], expanded=False):
            f = st.columns(5)
            hap = f[0].number_input(t["hap"], 0.0, 1000.0, value=None, step=0.5, key=f"cb_hap_{pk}")
            metais = {}
            for i, (m, lim) in enumerate(ad.METAIS_EBC_AGRO.items()):
                col = f[(i + 1) % 5]
                metais[m] = col.number_input(f"{m} (g/t; EBC-Agro ≤ {lim})", 0.0, 100000.0, value=None, step=1.0,
                                             key=f"cb_m_{m}_{pk}")
        with st.expander(t["proc"], expanded=False):
            g = st.columns(4)
            kwh = g[0].number_input(t["kwh"], 0.0, 2000.0, 120.0, 10.0, key="cb_kwh")
            fe = g[1].number_input(t["fe"], 0.0, 1.5, 0.0289, 0.005, format="%.4f", key="cb_fe")
            km_res = g[2].number_input(t["km_res"], 0.0, 2000.0, 0.0, 10.0, key="cb_kmr")
            km_bc = g[3].number_input(t["km_bc"], 0.0, 2000.0, 100.0, 10.0, key="cb_kmb")
            h = st.columns(4)
            partida = h[0].number_input(t["partida"], 0.0, 100.0, 5.0, 1.0, key="cb_part")
            aplic = h[1].number_input(t["aplic"], 0.0, 100.0, 3.0, 1.0, key="cb_apl")
            desc = h[2].number_input(t["desc"], 0.0, 50.0, 0.0, 1.0, key="cb_desc") / 100
        with st.expander(t["uso"], expanded=False):
            u = st.columns(4)
            solo = u[0].checkbox(t["solo"], True, key="cb_solo")
            um_ano = u[1].checkbox(t["um_ano"], True, key="cb_1ano")
            coord = u[2].checkbox(t["coord"], True, key="cb_coord")
            dose = u[3].number_input(t["dose"], 0.0, 200.0, 2.0, 1.0, key="cb_dose")
        s1, s2 = st.columns(2)
        escala = s1.number_input(t["escala"], 10.0, 1_000_000.0, 5000.0, 100.0, key="cb_escala")
        preco_pad = {"Puro": (MERCADOS["CRCF"]["preco_min"] + MERCADOS["CRCF"]["preco_max"]) / 2,
                     "VM0044": (MERCADOS["CRCF"]["preco_min"] + MERCADOS["CRCF"]["preco_max"]) / 2,
                     "CRCF": (MERCADOS["CRCF"]["preco_min"] + MERCADOS["CRCF"]["preco_max"]) / 2,
                     "SBCE": 120.0}[rota]
        preco = s2.number_input(t["preco"], 0.0, 1000.0, float(round(preco_pad, 1)), 5.0, key=f"cb_preco_{rota}")

    pb = bc.ParametrosBalanco(nome=t["presets"][pk], c_residuo=c_res, rendimento=rend, c_org=c_org, h_corg=h_c,
                              o_corg=o_c, temp_c=temp, alta_tecnologia=alta, f_fossil=fossil, kwh_t_residuo=kwh,
                              fe_rede_t_mwh=fe, km_residuo=km_res, km_biocarvao=km_bc, diesel_partida_l_t_bc=partida,
                              diesel_aplicacao_l_t_bc=aplic, desconto_incerteza=desc)
    if not monit:
        pb = replace(pb, temp_c=None)
    proj = ad.Projeto(nome=pb.nome, lodo_esgoto=(pk == "lodo"), risco_nao_biogenico=(pk == "lodo" or fossil > 0),
                      radiocarbono_feito=radio, temp_c=temp, temperatura_monitorada=monit, gases_queimados=alta,
                      h_corg=h_c, o_corg=o_c, c_org=c_org, hap16_g_t=hap,
                      metais_g_t={k: v for k, v in metais.items() if v is not None} or {},
                      uso_solo_agricola=solo, uso_em_ate_1_ano=um_ano, dose_acumulada_t_ha=dose,
                      coordenadas_registradas=coord, rota=rota, balanco=pb)
    res = ad.avaliar(proj, lang)
    r = res["balanco"]
    sem, tit = res["conclusao"]
    liq = max(r["liquida_tco2e_t_bc"], 0.0)
    cred_ano = liq * rend * escala if sem != "vermelho" else 0.0

    st.markdown(estilo.cartao_semaforo(sem, tit, f"{t['veredito']} · {t['rotas'][rota]} · {t['presets'][pk]}"),
                unsafe_allow_html=True)
    k = st.columns(6)
    k[0].metric(t["k1"], f"{r['liquida_tco2e_t_bc']:.2f} tCO₂e/t")
    k[1].metric(t["k2"], f"{r['liquida_tco2e_t_residuo']:.2f} tCO₂e/t")
    k[2].metric(t["k3"], f"{100 * r['rendimento_carbono']:.0f}%")
    k[3].metric(t["k4"], f"{r['fperm']:.2f}")
    k[4].metric(t["k5"], f"{cred_ano:,.0f} tCO₂e".replace(",", "." if lang == "pt" else ","))
    k[5].metric(t["k6"], f"US$ {cred_ano * preco:,.0f}".replace(",", "." if lang == "pt" else ","))

    st.markdown(t["cascata"])
    base = estilo.segmento(st, t["base"], ["residuo", "bc"], format_func=lambda b: t["base_res" if b == "residuo" else "base_bc"],
                           key="cb_base")
    _cascata_chart(st, bc.cascata(r, base), t, t["base_res" if base == "residuo" else "base_bc"])

    st.markdown(t["arvore"])
    st.markdown(_stepper(res, t, lang), unsafe_allow_html=True)

    with st.expander(t["tabela"], expanded=False):
        c = t["col"]
        tab = pd.DataFrame([{c["etapa"]: ad.ETAPAS[lang][x["etapa"]], c["camada"]: ad.CAMADAS[lang][x["camada"]],
                             c["criterio"]: x["criterio"], c["resultado"]: t["res"][x["resultado"]],
                             c["tipo"]: t["obrig"] if x["obrigatorio"] else t["indic"], c["fonte"]: x["fonte"],
                             c["acao"]: x["acao"]} for x in res["verificacoes"]])
        st.dataframe(tab, hide_index=True, width="stretch")
    pacote = {"projeto": proj.nome, "rota": rota, "parametros_balanco": bc.para_dict(pb),
              "balanco": {k: v for k, v in r.items()}, "verificacoes": res["verificacoes"],
              "conclusao": res["conclusao"], "escala_t_residuo_ano": escala, "credito_tco2e_ano": cred_ano,
              "preco_usd_t": preco}
    st.download_button(t["baixar"], json.dumps(pacote, ensure_ascii=False, indent=2, default=str).encode("utf-8"),
                       f"exemplo_{pk}_{rota}.json", "application/json", key="cb_json")
    st.caption(t["nota"])


def render_carbono_en(st, lang: str = "en"):
    render_carbono(st, "en")
