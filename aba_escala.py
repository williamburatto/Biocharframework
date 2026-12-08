"""
Aba "Verificação, escala e venda" (PT/EN).

Mostra, do talhão ao Brasil, o que a cooperativa precisa provar e vender:
1. ganho de fertilidade medido (amostras antes/depois com faixa-controle);
2. carbono aplicado por lote e o que já pode ser verificado;
3. carteira de créditos e venda, com antecipação de recebíveis pela cooperativa de crédito;
4. expansão por estado para um cenário de adesão de cooperativas.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

import estilo
from assistente import carregar_precalculado
from escala import (Venda, adesao_padrao, amostras_necessarias, carbono_lotes, exemplo_amostras, exemplo_lotes,
                    expansao, receita_venda, verificar_fertilidade)

ROTULO_ESCALA = "Verificação, escala e venda"
ROTULO_ESCALA_EN = "Verification, scale and sales"

T = {
    "pt": {
        "titulo": "Verificação, escala e venda",
        "passos": [("solo", "Prove a fertilidade", "Amostras antes e depois, com faixa-controle, mostram se o solo e a "
                    "produtividade melhoraram de fato."),
                   ("carbono", "Conte o carbono por lote", "Cada entrega de biocarvão vira toneladas de CO₂e com laudo, "
                    "temperatura e coordenadas."),
                   ("credito", "Venda e antecipe", "A cooperativa vende os créditos em lote e a cooperativa de crédito "
                    "antecipa a receita aos cooperados.")],
        "s1": "1. Ganho de fertilidade medido no campo",
        "s1_txt": "Carregue as análises de solo e a produtividade de talhões com biocarvão e de faixas-controle, antes e "
                  "depois da aplicação. O efeito é a diferença em diferenças por talhão, com intervalo de confiança de 95%.",
        "exemplo": "Usar dados de exemplo", "aviso_ex": "Dados de exemplo gerados pelo app, não medidos. Substitua pelos laudos.",
        "upl_am": "Planilha de amostras (CSV)", "mod_am": "Baixar modelo de amostras",
        "col_ind": "Indicador", "col_ef": "Efeito médio", "col_ic": "IC 95%", "col_rel": "Efeito relativo",
        "col_p": "p-valor", "col_n": "Talhões", "col_conf": "Ganho confirmado",
        "graf_ef": "Efeito relativo ao valor inicial (barra = IC 95%)",
        "plano": "Quantos talhões amostrar", "plano_ind": "Indicador", "plano_ef": "Menor ganho que se quer detectar",
        "plano_res": "Talhões pareados necessários (95% de confiança, poder de 80%)",
        "s2": "2. Carbono aplicado por lote",
        "s2_txt": "Cada linha é um lote entregue e aplicado. O app calcula a remoção líquida e lista o que falta para o lote "
                  "entrar na verificação (laudo, H/C_org ≤ 0,7, temperatura acima de 350 °C e coordenadas).",
        "upl_lt": "Planilha de lotes (CSV)", "mod_lt": "Baixar modelo de lotes", "emis": "Emissões do processo (t CO₂e por t de biocarvão)",
        "m_lotes": "Lotes", "m_bio": "Biocarvão aplicado (t)", "m_ver": "Pronto para verificação (t CO₂e)",
        "m_pend": "Com pendência (t CO₂e)",
        "s3": "3. Carteira de créditos e venda com a cooperativa de crédito",
        "s3_txt": "A cooperativa agropecuária agrupa os lotes e vende os créditos (Puro ou VM0044). A cooperativa de "
                  "crédito recebe a receita numa conta vinculada e pode antecipar parte dela aos cooperados antes da "
                  "emissão; o valor antecipado também serve de garantia para o crédito do biocarvão.",
        "esperado": "Somar a remoção esperada da próxima safra (área da barra lateral)",
        "preco": "Preço (US$ por t CO₂e)", "preco_h": "Média ponderada de biocarvão no CDR.fyi em 2026: cerca de US$ 136. "
                 "Use o preço do contrato.", "cambio": "Câmbio (R$/US$)", "taxas": "Registro, verificação e venda (%)",
        "pre": "Venda antecipada (%)", "desc": "Desconto da venda antecipada (%)",
        "ant": "Antecipação pela cooperativa de crédito (%)", "tx_ant": "Juros da antecipação (% a.a.)",
        "meses": "Meses até a emissão", "div": "Divisão da receita (cooperados / cooperativa / plataforma, %)",
        "m_vol": "Volume na carteira (t CO₂e)", "m_bruto": "Receita bruta", "m_liq": "Receita final",
        "m_ant": "Antecipado aos cooperados", "m_coop": "Para os cooperados", "m_cooperativa": "Para a cooperativa",
        "m_plat": "Para a plataforma",
        "papel": "O que a cooperativa de crédito ganha",
        "papel_txt": "- Novas operações de crédito rural com garantia em recebível de carbono (conta vinculada).\n"
                     "- Receita da antecipação e do serviço de conta vinculada.\n"
                     "- Carteira com benefício ambiental documentado por lote, útil para captar recursos verdes.\n"
                     "- Novos associados, trazidos pela cooperativa agropecuária.",
        "dossie": "Baixar lote de créditos para compradores (JSON)",
        "s4": "4. Expansão para cooperativas do Brasil",
        "s4_txt": "Resultados pré-calculados dos 616 municípios com ao menos três perfis medidos. Edite o cenário de adesão "
                  "(cooperativas por estado, área e fração que adere) para ver área, remoção, receita de carbono e crédito "
                  "rural necessário. Só entram municípios viáveis.",
        "cultura": "Cultura", "adub": "Adubação", "bio": "Biocarvão", "limiar": "Viável a partir de P(VPL > 0) =",
        "adesao": "Cenário de adesão (editável)", "adesao_cap": "Valores iniciais são um exemplo: 1 cooperativa por estado, "
                  "2.000 ha cada e 10% de adesão.",
        "e_coops": "Cooperativas", "e_ha": "Área com biocarvão (ha)", "e_t": "Remoção (t CO₂e por ano de aplicação)",
        "e_r": "Créditos de carbono (R$)", "e_cr": "Crédito rural para o biocarvão (R$)",
        "e_graf": "Remoção por estado (t CO₂e)", "sem_pre": "Arquivo precalculado.csv não encontrado.",
        "tab_cols": {"uf": "UF", "municipios": "Municípios", "viaveis": "Viáveis", "credito_ha": "t CO₂e/ha",
                     "aumento_pct": "Ganho de produtividade (%)", "ha": "Área (ha)", "tco2e": "t CO₂e",
                     "credito_rural_r": "Crédito rural (R$)"},
        "adub_op": {"sem_adubacao": "Sem adubação", "completa": "Adubação completa"},
        "bio_op": {"verde": "Resíduo verde", "lenhoso": "Lenhoso", "lodo": "Lodo de esgoto"},
        "cult_op": {"soja": "soja", "milho": "milho", "feijão": "feijão"},
        "status": {"verificável": "verificável", "pendente": "pendente"},
        "pend": {"laudo": "laudo", "H/C_org": "H/C_org", "temperatura": "temperatura", "coordenadas": "coordenadas"},
        "ind": {"ph": "pH", "v_pct": "V%", "corg_pct": "C orgânico (%)", "produtividade_t_ha": "Produtividade (t/ha)"},
        "sim": "Sim", "nao": "Não", "metodo": "Método",
        "lote_cols": {"lote": "Lote", "cooperado": "Cooperado", "data_aplicacao": "Aplicação",
                      "t_biocarvao_seco": "Biocarvão (t seca)", "fperm": "F_perm", "tco2e_liquido": "t CO₂e líquida",
                      "status": "Situação", "pendencias": "Pendências"},
    },
    "en": {
        "titulo": "Verification, scale and sales",
        "passos": [("solo", "Prove fertility", "Before and after samples with control strips show whether soil and yield "
                    "really improved."),
                   ("carbono", "Count carbon per batch", "Each biochar delivery becomes tonnes of CO₂e with lab report, "
                    "temperature and coordinates."),
                   ("credito", "Sell and advance", "The cooperative sells the credits in batches and the credit cooperative "
                    "advances the revenue to members.")],
        "s1": "1. Fertility gain measured in the field",
        "s1_txt": "Load the soil analyses and yields of fields with biochar and of control strips, before and after "
                  "application. The effect is the per-field difference in differences, with a 95% confidence interval.",
        "exemplo": "Use example data", "aviso_ex": "Example data generated by the app, not measured. Replace with lab reports.",
        "upl_am": "Samples file (CSV)", "mod_am": "Download samples template",
        "col_ind": "Indicator", "col_ef": "Mean effect", "col_ic": "95% CI", "col_rel": "Relative effect",
        "col_p": "p-value", "col_n": "Fields", "col_conf": "Gain confirmed",
        "graf_ef": "Effect relative to the initial value (bar = 95% CI)",
        "plano": "How many fields to sample", "plano_ind": "Indicator", "plano_ef": "Smallest gain to detect",
        "plano_res": "Paired fields needed (95% confidence, 80% power)",
        "s2": "2. Carbon applied per batch",
        "s2_txt": "Each row is a batch delivered and applied. The app computes the net removal and lists what is missing "
                  "before the batch can be verified (lab report, H/C_org ≤ 0.7, temperature above 350 °C, coordinates).",
        "upl_lt": "Batches file (CSV)", "mod_lt": "Download batches template", "emis": "Process emissions (t CO₂e per t biochar)",
        "m_lotes": "Batches", "m_bio": "Biochar applied (t)", "m_ver": "Ready for verification (t CO₂e)",
        "m_pend": "With pending items (t CO₂e)",
        "s3": "3. Credit portfolio and sales with the credit cooperative",
        "s3_txt": "The agricultural cooperative pools the batches and sells the credits (Puro or VM0044). The credit "
                  "cooperative receives the revenue in an escrow account and can advance part of it to members before "
                  "issuance; the advanced amount also secures the biochar loan.",
        "esperado": "Add the removal expected next season (area from the sidebar)",
        "preco": "Price (US$ per t CO₂e)", "preco_h": "Weighted average biochar price on CDR.fyi in 2026: about US$ 136. "
                 "Use the contract price.", "cambio": "Exchange rate (R$/US$)", "taxas": "Registry, verification and sales (%)",
        "pre": "Forward sale (%)", "desc": "Forward-sale discount (%)",
        "ant": "Advance by the credit cooperative (%)", "tx_ant": "Advance interest (% p.a.)",
        "meses": "Months to issuance", "div": "Revenue split (members / cooperative / platform, %)",
        "m_vol": "Volume in portfolio (t CO₂e)", "m_bruto": "Gross revenue", "m_liq": "Final revenue",
        "m_ant": "Advanced to members", "m_coop": "To members", "m_cooperativa": "To the cooperative",
        "m_plat": "To the platform",
        "papel": "What the credit cooperative gains",
        "papel_txt": "- New rural loans secured by carbon receivables (escrow account).\n"
                     "- Revenue from advances and from the escrow service.\n"
                     "- A portfolio with environmental benefit documented per batch, useful to raise green funding.\n"
                     "- New members, brought by the agricultural cooperative.",
        "dossie": "Download credit batch for buyers (JSON)",
        "s4": "4. Expansion to cooperatives across Brazil",
        "s4_txt": "Pre-computed results for the 616 municipalities with at least three measured profiles. Edit the adoption "
                  "scenario (cooperatives per state, area and adopting share) to see area, removal, carbon revenue and the "
                  "rural credit needed. Only viable municipalities count.",
        "cultura": "Crop", "adub": "Fertilisation", "bio": "Biochar", "limiar": "Viable from P(NPV > 0) =",
        "adesao": "Adoption scenario (editable)", "adesao_cap": "Initial values are an example: 1 cooperative per state, "
                  "2,000 ha each and 10% adoption.",
        "e_coops": "Cooperatives", "e_ha": "Area with biochar (ha)", "e_t": "Removal (t CO₂e per application year)",
        "e_r": "Carbon credits (R$)", "e_cr": "Rural credit for biochar (R$)",
        "e_graf": "Removal by state (t CO₂e)", "sem_pre": "File precalculado.csv not found.",
        "tab_cols": {"uf": "State", "municipios": "Municipalities", "viaveis": "Viable", "credito_ha": "t CO₂e/ha",
                     "aumento_pct": "Yield gain (%)", "ha": "Area (ha)", "tco2e": "t CO₂e",
                     "credito_rural_r": "Rural credit (R$)"},
        "adub_op": {"sem_adubacao": "Unfertilised", "completa": "Fully fertilised"},
        "bio_op": {"verde": "Green waste", "lenhoso": "Woody", "lodo": "Sewage sludge"},
        "cult_op": {"soja": "soybean", "milho": "maize", "feijão": "common bean"},
        "status": {"verificável": "verifiable", "pendente": "pending"},
        "pend": {"laudo": "lab report", "H/C_org": "H/C_org", "temperatura": "temperature", "coordenadas": "coordinates"},
        "ind": {"ph": "pH", "v_pct": "Base saturation (%)", "corg_pct": "Organic C (%)", "produtividade_t_ha": "Yield (t/ha)"},
        "sim": "Yes", "nao": "No", "metodo": "Method",
        "lote_cols": {"lote": "Batch", "cooperado": "Member", "data_aplicacao": "Applied on",
                      "t_biocarvao_seco": "Biochar (dry t)", "fperm": "F_perm", "tco2e_liquido": "Net t CO₂e",
                      "status": "Status", "pendencias": "Pending items"},
    },
}

METODO_EN = {"diferença em diferenças": "difference in differences",
             "antes/depois (sem controle)": "before/after (no control)"}


def _brl(x: float, lang: str) -> str:
    s = f"{x:,.0f}"
    return "R$ " + (s.replace(",", ".") if lang == "pt" else s)


def _num(x: float, lang: str, casas: int = 0) -> str:
    s = f"{x:,.{casas}f}"
    if lang == "pt":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def _pct(x: float, lang: str, casas: int = 1) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    s = f"{100 * x:.{casas}f}%"
    return s.replace(".", ",") if lang == "pt" else s


def _csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def render_escala(st, cenario, resultado: dict, lang: str = "pt"):
    t = T[lang]
    st.subheader(t["titulo"])
    for col, html in zip(st.columns(3), estilo.cartoes_passos(t["passos"])):
        col.markdown(html, unsafe_allow_html=True)
    st.write("")

    # ------------------------------------------------------------------ 1. fertilidade
    with st.container(border=True):
        st.markdown(f"**{t['s1']}**")
        st.caption(t["s1_txt"])
        a1, a2, a3 = st.columns([1, 2, 1])
        usar_ex = a1.checkbox(t["exemplo"], True, key="es_ex_am")
        arq = a2.file_uploader(t["upl_am"], type=["csv"], key="es_upl_am")
        a3.download_button(t["mod_am"], _csv(exemplo_amostras(2)), "modelo_amostras_solo.csv", "text/csv", key="es_mod_am")
        am = None
        if arq is not None:
            try:
                am = pd.read_csv(arq)
            except Exception as e:  # noqa: BLE001
                st.error(str(e))
        if am is None and usar_ex:
            am = exemplo_amostras()
            st.warning(t["aviso_ex"])
        if am is not None:
            ver = verificar_fertilidade(am)
            if not ver.empty:
                vis = pd.DataFrame({
                    t["col_ind"]: ver["indicador"].map(t["ind"]),
                    t["col_ef"]: [_num(x, lang, 2) for x in ver["efeito"]],
                    t["col_ic"]: [f"{_num(a, lang, 2)} a {_num(b, lang, 2)}" if lang == "pt" else f"{a:.2f} to {b:.2f}"
                                  for a, b in zip(ver["ic_inf"], ver["ic_sup"])],
                    t["col_rel"]: [_pct(x, lang) for x in ver["efeito_rel"]],
                    t["col_p"]: [f"{p:.3f}" for p in ver["p_valor"]],
                    t["col_n"]: ver["n_talhoes"],
                    t["col_conf"]: ver["confirmado"].map({True: t["sim"], False: t["nao"]}),
                    t["metodo"]: ver["metodo"] if lang == "pt" else ver["metodo"].map(METODO_EN),
                })
                st.dataframe(vis, hide_index=True, width="stretch")
                try:
                    import altair as alt
                    base_ = ver.assign(nome=ver["indicador"].map(t["ind"]),
                                       rel=ver["efeito_rel"],
                                       inf=ver["ic_inf"] / (ver["efeito"] / ver["efeito_rel"]),
                                       sup=ver["ic_sup"] / (ver["efeito"] / ver["efeito_rel"]))
                    barras = alt.Chart(base_).mark_bar(color="#2E7D4F").encode(
                        y=alt.Y("nome:N", title=""), x=alt.X("rel:Q", title=t["graf_ef"], axis=alt.Axis(format="%")))
                    erro = alt.Chart(base_).mark_errorbar(color="#1F2A24").encode(
                        y="nome:N", x="inf:Q", x2="sup:Q")
                    st.altair_chart(barras + erro, width="stretch")
                except Exception:  # noqa: BLE001
                    pass
                with st.expander(t["plano"], expanded=False):
                    b1, b2, b3 = st.columns(3)
                    ind = b1.selectbox(t["plano_ind"], list(ver["indicador"]), format_func=lambda k: t["ind"][k],
                                       key="es_plano_ind")
                    lin = ver[ver["indicador"] == ind].iloc[0]
                    alvo = b2.number_input(t["plano_ef"], 0.001, 100.0, float(round(max(abs(lin["efeito"]) / 2, 0.01), 3)),
                                           key="es_plano_ef")
                    b3.metric(t["plano_res"], amostras_necessarias(float(lin["desvio_padrao"]), float(alvo)))

    # ------------------------------------------------------------------ 2. carbono por lote
    with st.container(border=True):
        st.markdown(f"**{t['s2']}**")
        st.caption(t["s2_txt"])
        c1, c2, c3 = st.columns([1, 2, 1])
        usar_ex_l = c1.checkbox(t["exemplo"], True, key="es_ex_lt")
        arq_l = c2.file_uploader(t["upl_lt"], type=["csv"], key="es_upl_lt")
        c3.download_button(t["mod_lt"], _csv(exemplo_lotes(3)), "modelo_lotes_biocarvao.csv", "text/csv", key="es_mod_lt")
        emis = st.number_input(t["emis"], 0.0, 1.0, 0.042, 0.002, format="%.3f", key="es_emis")
        lt = None
        if arq_l is not None:
            try:
                lt = pd.read_csv(arq_l)
            except Exception as e:  # noqa: BLE001
                st.error(str(e))
        if lt is None and usar_ex_l:
            lt = exemplo_lotes()
            st.warning(t["aviso_ex"])
        ver_t = pend_t = 0.0
        lotes = pd.DataFrame()
        if lt is not None:
            lotes = carbono_lotes(lt, emis)
            ver_t = float(lotes.loc[lotes.status == "verificável", "tco2e_liquido"].sum())
            pend_t = float(lotes.loc[lotes.status == "pendente", "tco2e_liquido"].sum())
            m1, m2, m3, m4 = st.columns(4)
            m1.metric(t["m_lotes"], len(lotes))
            m2.metric(t["m_bio"], _num(lotes["t_biocarvao_seco"].sum(), lang, 1))
            m3.metric(t["m_ver"], _num(ver_t, lang, 1))
            m4.metric(t["m_pend"], _num(pend_t, lang, 1))
            vis = lotes[["lote", "cooperado", "data_aplicacao", "t_biocarvao_seco", "fperm", "tco2e_liquido", "status",
                         "pendencias"]].copy()
            vis["tco2e_liquido"] = vis["tco2e_liquido"].round(2)
            vis["status"] = vis["status"].map(t["status"])
            vis["pendencias"] = vis["pendencias"].map(
                lambda s: ", ".join(t["pend"].get(x.strip(), x.strip()) for x in s.split(",")) if s else "")
            st.dataframe(vis.rename(columns=t["lote_cols"]), hide_index=True, width="stretch")
            geo = lotes.dropna(subset=["lat", "lon"])
            if not geo.empty:
                st.map(geo, latitude="lat", longitude="lon", size=400)

    # ------------------------------------------------------------------ 3. carteira e venda
    with st.container(border=True):
        st.markdown(f"**{t['s3']}**")
        st.caption(t["s3_txt"])
        area = float(cenario.cultura.area_ha)
        esperado_t = float(resultado["resumo"].get("remocao_liquida_tco2e", 0.0))
        somar = st.checkbox(t["esperado"] + f" (+{_num(esperado_t, lang, 1)} t, {_num(area, lang, 0)} ha)", False,
                            key="es_somar")
        vol = ver_t + (esperado_t if somar else 0.0)
        d1, d2, d3, d4 = st.columns(4)
        preco = d1.number_input(t["preco"], 1.0, 1000.0, 136.0, 1.0, help=t["preco_h"], key="es_preco")
        cambio = d2.number_input(t["cambio"], 1.0, 20.0, 5.40, 0.05, key="es_cambio")
        taxas = d3.number_input(t["taxas"], 0.0, 50.0, 12.0, 1.0, key="es_taxas") / 100
        meses = int(d4.number_input(t["meses"], 1, 36, 9, 1, key="es_meses"))
        e1, e2, e3, e4 = st.columns(4)
        pre = e1.slider(t["pre"], 0, 100, 30, 5, key="es_pre") / 100
        desc = e2.slider(t["desc"], 0, 50, 20, 1, key="es_desc") / 100
        ant = e3.slider(t["ant"], 0, 90, 50, 5, key="es_ant") / 100
        tx_ant = e4.number_input(t["tx_ant"], 0.0, 60.0, 16.0, 0.5, key="es_tx_ant") / 100
        st.caption(t["div"])
        f1, f2, f3 = st.columns(3)
        fc = f1.number_input(t["m_coop"] + " (%)", 0.0, 100.0, 70.0, 1.0, key="es_fc")
        fco = f2.number_input(t["m_cooperativa"] + " (%)", 0.0, 100.0, 24.0, 1.0, key="es_fco")
        fp = f3.number_input(t["m_plat"] + " (%)", 0.0, 100.0, 6.0, 1.0, key="es_fp")
        soma = max(fc + fco + fp, 1e-9)
        v = Venda(preco_usd_t=preco, cambio=cambio, taxas_frac=taxas, frac_pre_venda=pre, desconto_pre_venda=desc,
                  frac_antecipada=ant, taxa_antecipacao_aa=tx_ant, meses_ate_emissao=meses,
                  frac_cooperados=fc / soma, frac_cooperativa=fco / soma, frac_plataforma=fp / soma)
        rv = receita_venda(vol, v)
        g1, g2, g3, g4 = st.columns(4)
        g1.metric(t["m_vol"], _num(vol, lang, 1))
        g2.metric(t["m_bruto"], _brl(rv["bruto_r"], lang))
        g3.metric(t["m_ant"], _brl(rv["antecipado_r"], lang))
        g4.metric(t["m_liq"], _brl(rv["final_r"], lang))
        h1, h2, h3 = st.columns(3)
        h1.metric(t["m_coop"], _brl(rv["cooperados_r"], lang))
        h2.metric(t["m_cooperativa"], _brl(rv["cooperativa_r"], lang))
        h3.metric(t["m_plat"], _brl(rv["plataforma_r"], lang))
        st.markdown(f"**{t['papel']}**")
        st.markdown(t["papel_txt"])
        if not lotes.empty:
            ok = lotes[lotes.status == "verificável"]
            dossie = {"esquema": "biocredito.lote_creditos/v1", "metodologia": "VM0044 v1.2 ou Puro (Edition 2025)",
                      "t_co2e_liquido": round(float(ok["tco2e_liquido"].sum()), 3), "n_lotes": int(len(ok)),
                      "lotes": ok[["lote", "data_aplicacao", "t_biocarvao_seco", "corg", "h_corg", "temp_c", "fperm",
                                   "tco2e_liquido", "lat", "lon"]].round(5).to_dict(orient="records"),
                      "preco_referencia_usd_t": preco, "venda_antecipada_frac": pre}
            dossie["hash_sha256"] = hashlib.sha256(json.dumps(dossie, sort_keys=True, default=str).encode()).hexdigest()
            st.download_button(t["dossie"], json.dumps(dossie, ensure_ascii=False, indent=2, default=str).encode("utf-8"),
                               "lote_creditos_biocredito.json", "application/json", key="es_dossie")

    # ------------------------------------------------------------------ 4. expansão
    with st.container(border=True):
        st.markdown(f"**{t['s4']}**")
        st.caption(t["s4_txt"])
        pre_df = carregar_precalculado()
        if pre_df is None:
            st.info(t["sem_pre"])
            return
        k1, k2, k3, k4 = st.columns(4)
        cultura = k1.selectbox(t["cultura"], ["soja", "milho", "feijão"], format_func=lambda k: t["cult_op"][k],
                               key="es_cult")
        adub = k2.selectbox(t["adub"], ["sem_adubacao", "completa"], format_func=lambda k: t["adub_op"][k], key="es_adub")
        bio = k3.selectbox(t["bio"], ["verde", "lenhoso", "lodo"], format_func=lambda k: t["bio_op"][k], key="es_bio")
        lim = k4.slider(t["limiar"], 0.5, 0.95, 0.70, 0.05, key="es_lim")
        st.markdown(f"**{t['adesao']}**")
        st.caption(t["adesao_cap"])
        ad0 = adesao_padrao(pre_df, cultura, adub, bio, lim)
        ad = st.data_editor(ad0, hide_index=True, num_rows="dynamic", key=f"es_adesao_{cultura}_{adub}_{bio}_{lim}",
                            width="stretch")
        area_cen = max(float(cenario.cultura.area_ha), 1e-9)
        custo_ha = float(resultado["componentes"]["custo_inicial"]) / area_cen
        ex = expansao(pre_df, cultura, adub, bio, ad, lim, 3, custo_ha, float(cenario.biocarvao.dose_t_ha))
        receita = float((ex["tco2e"] * v.preco_usd_t * v.cambio * (1 - v.taxas_frac)).sum())
        n1, n2, n3, n4, n5 = st.columns(5)
        n1.metric(t["e_coops"], _num(float((ex["cooperativas"] * (ex["ha"] > 0)).sum()), lang))
        n2.metric(t["e_ha"], _num(float(ex["ha"].sum()), lang))
        n3.metric(t["e_t"], _num(float(ex["tco2e"].sum()), lang))
        n4.metric(t["e_r"], _brl(receita, lang))
        n5.metric(t["e_cr"], _brl(float(ex["credito_rural_r"].sum()), lang))
        mostra = ex[ex["ha"] > 0]
        try:
            import altair as alt
            if not mostra.empty:
                st.altair_chart(alt.Chart(mostra).mark_bar(color="#2E7D4F").encode(
                    x=alt.X("uf:N", sort="-y", title=""), y=alt.Y("tco2e:Q", title=t["e_graf"])), width="stretch")
        except Exception:  # noqa: BLE001
            pass
        tab = ex[["uf", "municipios", "viaveis", "credito_ha", "aumento_pct", "ha", "tco2e", "credito_rural_r"]].copy()
        tab = tab.round({"credito_ha": 2, "aumento_pct": 1, "ha": 0, "tco2e": 0, "credito_rural_r": 0})
        st.dataframe(tab.rename(columns=t["tab_cols"]), hide_index=True, width="stretch")
        try:
            from aba_brasil import _mapa
            r = pre_df[(pre_df.cultura == cultura) & (pre_df.adubacao == adub) & (pre_df.biocarvao == bio)
                       & (pre_df.n_perfis >= 3)].dropna(subset=["lat", "lon"])
            _mapa(st, r, lim, lang)
        except Exception:  # noqa: BLE001
            pass


def render_escala_en(st, cenario, resultado: dict, lang: str = "en"):
    render_escala(st, cenario, resultado, "en")
