"""
Aba "Usina de biocarvão": quanto custa à agroindústria (ou à cooperativa) produzir biocarvão com o próprio
resíduo, a que preço precisa vender e quanto ganha com calor e carbono. O preço pode ser enviado ao Painel da
cooperativa. Textos em PT e EN ficam aqui para não alterar os índices do gerador do app em inglês.
"""

from __future__ import annotations

import pandas as pd

import estilo
from assistente import TXT
from coop_emissoes import CAMBIO, RESIDUOS, fator_por_tonelada
from mercados import MERCADOS
from usina import ParametrosUsina, calcular, curva_preco

ROTULO_USINA = "Usina de biocarvão"
ROTULO_USINA_EN = "Biochar plant"

T = {
    "pt": {
        "titulo": "Usina de biocarvão na agroindústria",
        "intro": "Quanto custa produzir biocarvão com o resíduo da sua agroindústria ou cooperativa, a que preço "
                 "vender aos produtores e quanto o calor da pirólise e o carbono ajudam a pagar a planta.",
        "passos": [("solo", "Resíduo vira produto", "Casca, palha, bagaço ou cavaco deixam de ser custo de descarte "
                    "e viram biocarvão."),
                   ("credito", "Calor que economiza", "Os gases da pirólise geram calor que substitui lenha, cavaco "
                    "ou gás nas caldeiras e secadores."),
                   ("carbono", "Preço para a cooperativa", "O app calcula o preço mínimo de venda e o envia ao Painel "
                    "da cooperativa.")],
        "residuo": "Resíduo", "t_ano": "Resíduo seco disponível (t/ano)", "rend": "Rendimento em biocarvão (%)",
        "c_res": "Custo do resíduo (R$/t; 0 se próprio)",
        "planta": "Custos da planta e energia (valores de partida: substitua pela cotação do fornecedor)",
        "capex": "Investimento (R$)", "vida": "Vida útil (anos)", "taxa": "Taxa de desconto (% ao ano)",
        "fixo": "Custo fixo (R$/ano)", "var": "Custo variável (R$/t de biocarvão)",
        "calor": "Calor disponível (GJ/t de resíduo)", "aprov": "Calor aproveitado na planta (%)",
        "vcalor": "Valor do combustível substituído (R$/GJ)",
        "venda": "**Venda e carbono**", "preco": "Preço de venda do biocarvão (R$/t)",
        "mercado": "Mercado de carbono", "parcela": "Parcela do carbono da usina (%)",
        "parcela_dica": "Definida na seção Titularidade do carbono do Painel da cooperativa.",
        "frete": "Frete até as propriedades (R$/t)",
        "k_prod": "Biocarvão produzido", "k_area": "Área atendida (2 t/ha)", "k_custo": "Custo de produção",
        "k_min": "Preço mínimo de venda", "k_vpl": "VPL da usina", "k_tir": "TIR", "k_pay": "Retorno do investimento",
        "anos": "{n} anos", "nunca": "não retorna",
        "composicao": "**Composição do custo por tonelada de biocarvão**",
        "itens": {"capex": "Investimento (anualizado)", "fixo": "Custo fixo", "variavel": "Custo variável",
                  "residuo": "Resíduo", "calor": "Calor aproveitado (abate)", "carbono": "Carbono da usina (abate)"},
        "eixo_c": "R$ por tonelada",
        "curva": "**VPL da usina conforme o preço de venda do biocarvão**", "eixo_x": "Preço de venda (R$/t)",
        "eixo_y": "VPL (R$)",
        "veredito_ok": "Vendendo a **R$ {p}/t**, a usina se paga (VPL de {v}). O preço mínimo é **R$ {m}/t**; "
                       "com o frete, o biocarvão chega ao produtor por **R$ {e}/t**.",
        "veredito_nao": "A **R$ {p}/t**, a usina não se paga (VPL de {v}). Seria preciso vender a pelo menos "
                        "**R$ {m}/t**, aumentar o resíduo processado ou reduzir o investimento.",
        "enviar": "Usar R$ {p}/t + frete no Painel da cooperativa", "enviado": "Preço enviado ao Painel da cooperativa.",
        "sem_credito": "Este tipo de biocarvão não atinge o carbono mínimo de certificação com os parâmetros de "
                       "referência: a usina não conta com receita de carbono.",
        "nota": "Pirólise lenta a ~500 °C. Investimento, custos, rendimento e calor são hipóteses de partida; o "
                "resultado depende da cotação do reator, da umidade do resíduo e do uso real do calor.",
    },
    "en": {
        "titulo": "Biochar plant at the agro-industry",
        "intro": "How much it costs to make biochar from your agro-industry's or cooperative's residue, what price "
                 "to sell it to farmers and how much pyrolysis heat and carbon help pay for the plant.",
        "passos": [("solo", "Residue becomes product", "Husks, straw, bagasse or wood chips stop being a disposal "
                    "cost and become biochar."),
                   ("credito", "Heat that saves money", "Pyrolysis gases produce heat that replaces firewood, chips "
                    "or gas in boilers and dryers."),
                   ("carbono", "Price for the cooperative", "The app computes the minimum selling price and sends it "
                    "to the Cooperative dashboard.")],
        "residuo": "Residue", "t_ano": "Dry residue available (t/year)", "rend": "Biochar yield (%)",
        "c_res": "Residue cost (R$/t; 0 if own)",
        "planta": "Plant and energy costs (starting values: replace with the supplier's quote)",
        "capex": "Investment (R$)", "vida": "Lifetime (years)", "taxa": "Discount rate (% per year)",
        "fixo": "Fixed cost (R$/year)", "var": "Variable cost (R$/t of biochar)",
        "calor": "Heat available (GJ/t of residue)", "aprov": "Heat used at the plant (%)",
        "vcalor": "Value of fuel replaced (R$/GJ)",
        "venda": "**Sales and carbon**", "preco": "Biochar selling price (R$/t)",
        "mercado": "Carbon market", "parcela": "Plant's share of carbon (%)",
        "parcela_dica": "Set in the Carbon ownership section of the Cooperative dashboard.",
        "frete": "Freight to farms (R$/t)",
        "k_prod": "Biochar produced", "k_area": "Area served (2 t/ha)", "k_custo": "Production cost",
        "k_min": "Minimum selling price", "k_vpl": "Plant NPV", "k_tir": "IRR", "k_pay": "Payback",
        "anos": "{n} years", "nunca": "no payback",
        "composicao": "**Cost breakdown per tonne of biochar**",
        "itens": {"capex": "Investment (annualised)", "fixo": "Fixed cost", "variavel": "Variable cost",
                  "residuo": "Residue", "calor": "Heat used (credit)", "carbono": "Plant's carbon (credit)"},
        "eixo_c": "R$ per tonne",
        "curva": "**Plant NPV by biochar selling price**", "eixo_x": "Selling price (R$/t)", "eixo_y": "NPV (R$)",
        "veredito_ok": "Selling at **R$ {p}/t**, the plant pays off (NPV {v}). The minimum price is **R$ {m}/t**; "
                       "with freight, biochar reaches the farmer at **R$ {e}/t**.",
        "veredito_nao": "At **R$ {p}/t**, the plant does not pay off (NPV {v}). It would need to sell at least at "
                        "**R$ {m}/t**, process more residue or cut the investment.",
        "enviar": "Use R$ {p}/t + freight in the Cooperative dashboard", "enviado": "Price sent to the Cooperative dashboard.",
        "sem_credito": "This biochar type does not reach the minimum carbon content for certification with the "
                       "reference parameters: the plant has no carbon revenue.",
        "nota": "Slow pyrolysis at ~500 °C. Investment, costs, yield and heat are starting assumptions; the result "
                "depends on the reactor quote, residue moisture and actual heat use.",
    },
}


def _brl(x: float, lang: str) -> str:
    s = f"{x:,.0f}"
    return ("-" if x < 0 else "") + "R$ " + (s.lstrip("-").replace(",", ".") if lang == "pt" else s.lstrip("-"))


def _n(x: float, lang: str, dec: int = 0) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "pt" else s


def _enviar_preco(st, preco, frete):
    st.session_state["coop_pconj"] = float(preco)
    st.session_state["coop_fconj"] = float(frete)
    st.session_state["usina_enviado"] = True


def render_usina(st, lang: str = "pt"):
    t, tx = T[lang], TXT[lang]
    nome = "nome_pt" if lang == "pt" else "nome_en"
    st.subheader(t["titulo"])
    for col, html in zip(st.columns(3), estilo.cartoes_passos(t["passos"])):
        col.markdown(html, unsafe_allow_html=True)
    st.write("")
    st.markdown(t["intro"])

    with st.container(border=True):
        a1, a2, a3, a4 = st.columns([1.6, 1, 1, 1])
        idx = a1.selectbox(t["residuo"], range(len(RESIDUOS)),
                           format_func=lambda i: (RESIDUOS[i][1] if lang == "pt" else RESIDUOS[i][2])
                           + f" · {tx[RESIDUOS[i][3]]}", key="us_res")
        classe = RESIDUOS[idx][3]
        t_ano = a2.number_input(t["t_ano"], 100.0, 500_000.0, 5000.0, 100.0, key="us_t")
        rend = a3.number_input(t["rend"], 5.0, 80.0, float(100 * RESIDUOS[idx][4]), 1.0, key=f"us_rend_{idx}") / 100
        c_res = a4.number_input(t["c_res"], 0.0, 1000.0, 0.0, 10.0, key="us_cres")
        with st.expander(t["planta"], expanded=False):
            b1, b2, b3, b4 = st.columns(4)
            capex = b1.number_input(t["capex"], 0.0, 500_000_000.0, 6_000_000.0, 100_000.0, key="us_capex")
            vida = b2.number_input(t["vida"], 3, 40, 15, 1, key="us_vida")
            taxa = b3.number_input(t["taxa"], 0.0, 40.0, 12.0, 0.5, key="us_taxa") / 100
            fixo = b4.number_input(t["fixo"], 0.0, 50_000_000.0, 600_000.0, 10_000.0, key="us_fixo")
            c1, c2, c3, c4 = st.columns(4)
            var = c1.number_input(t["var"], 0.0, 5_000.0, 150.0, 10.0, key="us_var")
            calor = c2.number_input(t["calor"], 0.0, 20.0, 6.0, 0.5, key="us_calor")
            aprov = c3.number_input(t["aprov"], 0.0, 100.0, 60.0, 5.0, key="us_aprov") / 100
            vcalor = c4.number_input(t["vcalor"], 0.0, 300.0, 30.0, 1.0, key="us_vcalor")
        st.markdown(t["venda"])
        d1, d2, d3, d4 = st.columns(4)
        preco = d1.number_input(t["preco"], 0.0, 10_000.0, 800.0, 10.0, key="us_preco")
        frete = d2.number_input(t["frete"], 0.0, 2_000.0, 80.0, 10.0, key="us_frete")
        mercados_ok = ["CRCF", "SBCE", "GX", "UKETS", "NENHUM"]
        mk = d3.selectbox(t["mercado"], mercados_ok, format_func=lambda k: MERCADOS[k][nome], key="us_mk")
        parcela = d4.number_input(t["parcela"], 0.0, 100.0, float(st.session_state.get("tit_usina", 5.0)), 1.0,
                                  key="us_parcela", help=t["parcela_dica"]) / 100

    m = MERCADOS[mk]
    fator = fator_por_tonelada(classe, 2.0)
    p = ParametrosUsina(residuo_t_ano=t_ano, rendimento=rend, custo_residuo_r_t=c_res, capex_r=capex,
                        vida_anos=int(vida), taxa_desconto=taxa, opex_fixo_r_ano=fixo, opex_var_r_t=var,
                        calor_gj_t_residuo=calor, calor_aproveitado=aprov, valor_calor_r_gj=vcalor,
                        preco_venda_r_t=preco, tco2e_t_biocarvao=fator,
                        preco_carbono_usd_t=(m["preco_min"] + m["preco_max"]) / 2, cambio=CAMBIO,
                        parcela_carbono_usina=parcela)
    r = calcular(p)

    k = st.columns(7)
    k[0].metric(t["k_prod"], f"{_n(r['producao_t'], lang)} t")
    k[1].metric(t["k_area"], f"{_n(r['producao_t'] / 2, lang)} ha")
    k[2].metric(t["k_custo"], f"{_brl(r['custo_nivelado_r_t'], lang)}/t")
    k[3].metric(t["k_min"], f"{_brl(r['preco_equilibrio_r_t'], lang)}/t")
    k[4].metric(t["k_vpl"], _brl(r["vpl_r"], lang))
    k[5].metric(t["k_tir"], "—" if r["tir"] != r["tir"] else f"{_n(100 * r['tir'], lang, 1)}%")
    k[6].metric(t["k_pay"], t["anos"].format(n=r["payback_anos"]) if r["payback_anos"] else t["nunca"])

    ok = r["vpl_r"] >= 0
    texto = (t["veredito_ok"] if ok else t["veredito_nao"]).format(
        p=_n(preco, lang), v=_brl(r["vpl_r"], lang), m=_n(r["preco_equilibrio_r_t"], lang),
        e=_n(preco + frete, lang))
    st.markdown(estilo.cartao_semaforo("verde" if ok else "vermelho",
                                       t["k_vpl"] + ": " + _brl(r["vpl_r"], lang), texto), unsafe_allow_html=True)
    if fator <= 0:
        st.warning(t["sem_credito"])

    st.button(t["enviar"].format(p=_n(preco, lang)), key="us_enviar", on_click=_enviar_preco,
              args=(st, preco, frete), type="primary")
    if st.session_state.get("usina_enviado"):
        st.success(t["enviado"])

    e1, e2 = st.columns(2)
    with e1:
        st.markdown(t["composicao"])
        prod = max(r["producao_t"], 1e-9)
        it = t["itens"]
        comp = pd.DataFrame({
            "item": [it["capex"], it["fixo"], it["variavel"], it["residuo"], it["calor"], it["carbono"]],
            t["eixo_c"]: [r["custos_ano"]["capex"] / prod, r["custos_ano"]["fixo"] / prod,
                          r["custos_ano"]["variavel"] / prod, r["custos_ano"]["residuo"] / prod,
                          -r["calor_r_ano"] / prod, -r["carbono_usina_r_ano"] / prod],
        })
        try:
            st.bar_chart(comp, x="item", y=t["eixo_c"], horizontal=True, color=estilo.VERDE, sort=False)
        except Exception:
            st.bar_chart(comp.set_index("item"), horizontal=True)
    with e2:
        st.markdown(t["curva"])
        pts = curva_preco(p, range(0, 2001, 100))
        cv = pd.DataFrame(pts, columns=[t["eixo_x"], t["eixo_y"]]).set_index(t["eixo_x"])
        st.area_chart(cv, color=estilo.VERDE)
    st.caption(t["nota"])


def render_usina_en(st, lang: str = "en"):
    render_usina(st, "en")
