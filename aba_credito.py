"""
Aba "Crédito, P2P e parceiros": de onde vem o dinheiro para comprar e aplicar o biocarvão.

1. Operação e enquadramento do produtor.
2. Marketplace P2P (SEP): rating, taxa ao tomador, captação e conta reserva com receita de carbono.
3. Comparação das fontes: crédito rural oficial (Plano Safra 2026/27), cooperativa de crédito, cooperativa agrícola
   (barter/CPR), agfintech, P2P e propostas recebidas dos parceiros.
4. Pedido de cotação aos parceiros (arquivo ou API) e importação das propostas.

Os textos em PT e EN ficam aqui para não alterar os índices do gerador do app em inglês.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

import estilo
from credito import STATUS, PerfilProdutor, catalogo_padrao, comparar, linhas_de_propostas, taxa_barter
from p2p import ParametrosP2P, checklist_sep, livro_ofertas, precificar
from parceiros import CANAIS, Parceiro, enviar, ler_propostas, modelo_csv_bytes, pedido_cotacao, registro_padrao

T = {
    "pt": {
        "titulo": "Crédito, P2P e parceiros",
        "passos": [("credito", "Compare as fontes", "Crédito rural oficial, cooperativa de crédito, barter da cooperativa, "
                    "agfintech e P2P lado a lado, com o custo efetivo e o risco de cada uma."),
                   ("solo", "Risco do seu talhão", "Cada linha é testada nas mesmas simulações de produtividade, clima e "
                    "carbono do município."),
                   ("carbono", "Carbono como garantia", "Parte da receita de carbono numa conta reserva reduz a "
                    "inadimplência e o juro do P2P.")],
        "intro": "Escolha quanto financiar e o enquadramento do produtor. O app aplica o cronograma de cada linha aos "
                 "fluxos simulados do talhão e indica a mais barata entre as que o produtor consegue pagar.",
        "s1": "1. Operação e produtor", "valor": "Valor a financiar (R$)",
        "valor_h": "Compra, frete e aplicação do biocarvão, calculados na barra lateral. Reduza se parte for paga à vista.",
        "tol": "Inadimplência máxima aceita", "tol_h": "Linhas com probabilidade de inadimplência acima disto não são recomendadas.",
        "reserva": "Receita de carbono na conta reserva (todas as linhas)",
        "reserva_h": "Fração da receita de carbono depositada numa conta vinculada ao credor. Cobre parcelas em anos ruins; "
                     "o saldo volta ao produtor no fim.",
        "enq": "Enquadramento do produtor", "pronaf": "Pronaf (CAF ativo)", "pronamp": "Pronamp",
        "cooperado": "Sócio de cooperativa agropecuária", "associado": "Associado a cooperativa de crédito",
        "s2": "2. Marketplace P2P (Sociedade de Empréstimo entre Pessoas)",
        "s2_txt": "Investidores financiam a operação por uma SEP autorizada pelo Banco Central. A taxa ao tomador é a "
                  "menor que paga ao investidor, já descontadas as perdas simuladas, a taxa de referência mais um prêmio "
                  "pelo rating.",
        "selic": "Taxa de referência (Selic/CDI, % a.a.)", "selic_h": "Selic de 13,75% a.a. (Copom, nov./2026). Use o CDI do dia.",
        "tarifa_sep": "Tarifa da SEP (% do valor)", "prazo": "Prazo (anos)", "carencia": "Carência (anos)",
        "reserva_p2p": "Receita de carbono na conta reserva (P2P)", "ticket": "Ticket médio do investidor (R$)",
        "limite": "Aplicar limite por credor", "limite_h": "Opcional. Confirme na regra vigente da SEP (Res. CMN 5.050/2022) "
                  "se há limite por credor para o mesmo devedor.", "limite_v": "Limite por credor (R$)",
        "rating": "Rating", "taxa_tom": "Taxa ao tomador", "alvo": "Retorno exigido pelo investidor",
        "pd": "Inadimplência simulada", "tir_inv": "Retorno médio do investidor",
        "listavel": "Operação listável no marketplace", "nao_listavel": "Operação não listável no marketplace",
        "listavel_txt": "Rating {r}, taxa de {tx} a.a. ao produtor e retorno médio de {ri} ao investidor, já descontadas "
                        "as perdas.",
        "nao_listavel_txt": "Nenhuma taxa até 50% a.a. paga ao investidor o retorno exigido, porque a inadimplência sobe "
                            "junto com a parcela. Aumente a conta reserva de carbono, alongue o prazo ou reduza o valor.",
        "efeito": "Efeito da conta reserva de carbono", "sem_res": "Sem conta reserva", "com_res": "Com conta reserva",
        "livro": "Captação simulada", "n_inv": "Investidores", "maior": "Maior participação", "hhi": "Concentração (HHI)",
        "check": "Requisitos da operação P2P", "hist": "Retorno anual do investidor nas simulações",
        "s3": "3. Comparar fontes de crédito",
        "s3_txt": "Taxas oficiais: Plano Safra 2026/27. Taxa livre (cooperativa de crédito e agfintech): valores de exemplo, "
                  "edite com a proposta recebida. O barter usa a calculadora abaixo; o P2P usa a taxa da seção 2.",
        "editar": "Editar condições das linhas", "barter": "Calculadora de barter (cooperativa agrícola)",
        "b_valor": "Valor dos insumos à vista (R$)", "b_saca": "Preço esperado da saca na entrega (R$)",
        "b_sacas": "Sacas a entregar (total)", "b_safras": "Safras de entrega", "b_meses": "Meses até a 1ª entrega",
        "b_taxa": "Taxa anual implícita da troca", "b_txt": "Para o mesmo valor, quanto maior a quantidade de sacas exigida, "
                  "maior o juro embutido. O preço da saca na entrega fixa o custo em produto, não em reais. O número inicial de "
                  "sacas é só um exemplo (12% acima do valor à vista): use o da proposta da cooperativa.",
        "propostas": "Importar propostas recebidas (CSV)", "modelo": "Baixar modelo de planilha",
        "recomendada": "Linha recomendada", "rec_txt": "{l}: CET de {c} a.a., inadimplência simulada de {p} e "
                       "chance de {v} de VPL positivo para o produtor.",
        "nenhuma": "Nenhuma linha atende à inadimplência máxima",
        "nenhuma_txt": "Aumente a conta reserva de carbono, reduza o valor financiado, alongue o prazo ou revise a "
                       "dose e o município.",
        "inelegivel": "Linhas fora do enquadramento informado aparecem na tabela, mas não são recomendadas.",
        "graf_x": "Custo efetivo total (a.a.)", "graf_y": "Probabilidade de inadimplência",
        "s4": "4. Pedir cotação aos parceiros",
        "s4_txt": "O app não tem contrato com nenhuma instituição. O pedido de cotação sai em JSON, sem dados pessoais, "
                  "para envio por e-mail ou portal; com contrato e credenciais, o mesmo pedido vai por API.",
        "parceiros": "Parceiros", "escolher": "Enviar pedido a", "baixar_ped": "Baixar pedidos de cotação (JSON)",
        "enviar_api": "Enviar pelos parceiros com API configurada", "token": "Token da API (não é salvo)",
        "status_api": "Retorno da API", "ver_json": "Ver pedido",
        "estruturas": "Estruturas para a cooperativa: fundo com cotas e pacote de originação",
        "estruturas_txt": "Para carteiras de vários cooperados, a cooperativa pode reunir as operações num fundo com cota "
                          "subordinada e gerar o pacote de originação que acompanha o pedido de crédito.",
        "cols": {"Linha": "Linha", "Tipo": "Tipo", "Dado": "Origem do dado", "Elegível": "Elegível",
                 "CET (a.a.)": "CET (a.a.)", "Maior parcela (R$)": "Maior parcela (R$)",
                 "P(inadimplência)": "P(inadimplência)", "P(VPL > 0) do produtor": "P(VPL > 0) do produtor",
                 "VPL mediano do produtor (R$)": "VPL mediano do produtor (R$)", "Recomendada": "Recomendada",
                 "Garantia": "Garantia"},
        "tipos": {"oficial": "Crédito rural oficial", "cooperativa_credito": "Cooperativa de crédito",
                  "cooperativa_agricola": "Cooperativa agrícola", "agfintech": "Agfintech", "p2p": "P2P (SEP)",
                  "proposta": "Proposta recebida"},
        "status": {k: v for k, v in STATUS.items()},
        "sim": "Sim", "nao": "Não",
    },
    "en": {
        "titulo": "Credit, P2P and partners",
        "passos": [("credito", "Compare the sources", "Official rural credit, credit cooperative, cooperative barter, "
                    "agfintech and P2P side by side, with the effective cost and risk of each."),
                   ("solo", "Risk of your field", "Each line is tested on the same yield, weather and carbon simulations "
                    "of the municipality."),
                   ("carbono", "Carbon as collateral", "Part of the carbon revenue in a reserve account lowers default and "
                    "the P2P interest rate.")],
        "intro": "Choose how much to finance and the farmer's eligibility. The app applies each line's schedule to the "
                 "simulated cash flows and points to the cheapest line the farmer can repay.",
        "s1": "1. Operation and farmer", "valor": "Amount to finance (R$)",
        "valor_h": "Purchase, freight and application of biochar, from the sidebar. Reduce it if part is paid upfront.",
        "tol": "Maximum accepted default", "tol_h": "Lines with a default probability above this are not recommended.",
        "reserva": "Carbon revenue in the reserve account (all lines)",
        "reserva_h": "Share of carbon revenue deposited in an account pledged to the lender. It covers instalments in bad "
                     "years; the balance returns to the farmer at the end.",
        "enq": "Farmer eligibility", "pronaf": "Pronaf (family farmer)", "pronamp": "Pronamp (mid-size farmer)",
        "cooperado": "Member of an agricultural cooperative", "associado": "Member of a credit cooperative",
        "s2": "2. P2P marketplace (peer-to-peer lending company, SEP)",
        "s2_txt": "Investors fund the operation through an SEP authorised by the Central Bank of Brazil. The borrower rate "
                  "is the lowest that pays investors, after simulated losses, the reference rate plus a rating premium.",
        "selic": "Reference rate (Selic/CDI, % p.a.)", "selic_h": "Selic at 13.75% p.a. (Copom, Nov 2026). Use the current CDI.",
        "tarifa_sep": "SEP fee (% of amount)", "prazo": "Term (years)", "carencia": "Grace period (years)",
        "reserva_p2p": "Carbon revenue in the reserve account (P2P)", "ticket": "Average investor ticket (R$)",
        "limite": "Apply per-lender limit", "limite_h": "Optional. Check the current SEP rule (CMN Resolution 5,050/2022) "
                  "for any limit per lender and borrower.", "limite_v": "Limit per lender (R$)",
        "rating": "Rating", "taxa_tom": "Borrower rate", "alvo": "Investor required return",
        "pd": "Simulated default", "tir_inv": "Average investor return",
        "listavel": "Operation can be listed on the marketplace", "nao_listavel": "Operation cannot be listed",
        "listavel_txt": "Rating {r}, {tx} p.a. to the farmer and an average investor return of {ri} after losses.",
        "nao_listavel_txt": "No rate up to 50% p.a. pays investors the required return, because default rises with the "
                            "instalment. Increase the carbon reserve, extend the term or reduce the amount.",
        "efeito": "Effect of the carbon reserve account", "sem_res": "Without reserve", "com_res": "With reserve",
        "livro": "Simulated funding", "n_inv": "Investors", "maior": "Largest share", "hhi": "Concentration (HHI)",
        "check": "P2P operation requirements", "hist": "Investor annual return across simulations",
        "s3": "3. Compare credit sources",
        "s3_txt": "Official rates: Plano Safra 2026/27. Free-rate lines (credit cooperative and agfintech): example values, "
                  "edit them with the offer received. Barter uses the calculator below; P2P uses the rate of section 2.",
        "editar": "Edit line conditions", "barter": "Barter calculator (agricultural cooperative)",
        "b_valor": "Upfront value of inputs (R$)", "b_saca": "Expected price per 60 kg bag at delivery (R$)",
        "b_sacas": "Bags to deliver (total)", "b_safras": "Delivery harvests", "b_meses": "Months to first delivery",
        "b_taxa": "Implicit annual rate of the barter", "b_txt": "For the same value, the more bags required, the higher "
                  "the embedded interest. The bag price fixes the cost in product, not in reais. The initial number of bags is "
                  "only an example (12% above the upfront value): use the cooperative's offer.",
        "propostas": "Import offers received (CSV)", "modelo": "Download template",
        "recomendada": "Recommended line", "rec_txt": "{l}: effective cost {c} p.a., simulated default {p} and a {v} "
                       "chance of positive NPV for the farmer.",
        "nenhuma": "No line meets the maximum default",
        "nenhuma_txt": "Increase the carbon reserve, reduce the amount financed, extend the term or revise the dose "
                       "and municipality.",
        "inelegivel": "Lines outside the stated eligibility appear in the table but are not recommended.",
        "graf_x": "Effective annual cost", "graf_y": "Default probability",
        "s4": "4. Request offers from partners",
        "s4_txt": "The app has no contract with any institution. The request is exported as JSON, with no personal data, "
                  "to send by e-mail or portal; with a contract and credentials, the same request goes by API.",
        "parceiros": "Partners", "escolher": "Send request to", "baixar_ped": "Download offer requests (JSON)",
        "enviar_api": "Send to partners with an API configured", "token": "API token (not stored)",
        "status_api": "API response", "ver_json": "View request",
        "estruturas": "Structures for the cooperative: tranched fund and origination package",
        "estruturas_txt": "For portfolios of many members, the cooperative can pool the loans in a fund with a "
                          "subordinated tranche and generate the origination package that goes with the credit request.",
        "cols": {"Linha": "Line", "Tipo": "Type", "Dado": "Data origin", "Elegível": "Eligible",
                 "CET (a.a.)": "Effective cost (p.a.)", "Maior parcela (R$)": "Largest instalment (R$)",
                 "P(inadimplência)": "P(default)", "P(VPL > 0) do produtor": "Farmer P(NPV > 0)",
                 "VPL mediano do produtor (R$)": "Farmer median NPV (R$)", "Recomendada": "Recommended",
                 "Garantia": "Collateral"},
        "tipos": {"oficial": "Official rural credit", "cooperativa_credito": "Credit cooperative",
                  "cooperativa_agricola": "Agricultural cooperative", "agfintech": "Agfintech", "p2p": "P2P (SEP)",
                  "proposta": "Offer received"},
        "status": {"oficial": "Official Plano Safra 2026/27 rate", "estimativa": "Example value: replace with the offer",
                   "calculada": "Calculated by the app", "proposta": "Offer received from the partner"},
        "sim": "Yes", "nao": "No",
    },
}

NOMES_EN = {
    "pronaf": "Pronaf — investment", "pronamp": "Pronamp — investment", "renovagro_rec": "RenovAgro — Recovery/Conversion",
    "renovagro": "RenovAgro — other purposes", "invest_emp": "Business investment (controlled rate)",
    "coop_credito": "Credit cooperative — free rate", "barter": "Agricultural cooperative — barter/CPR",
    "agfintech": "Agfintech (SCD) — financial CPR", "p2p": "P2P (SEP) — BioCrédito marketplace",
}


def _brl(x: float, lang: str) -> str:
    s = f"{x:,.0f}"
    return "R$ " + (s.replace(",", ".") if lang == "pt" else s)


def _pct(x: float, lang: str, casas: int = 1) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    s = f"{100 * x:.{casas}f}%"
    return s.replace(".", ",") if lang == "pt" else s


def _memo(st, chave: str, fn):
    """Guarda resultados pesados na sessão (evita recalcular a cada clique)."""
    try:
        cache = st.session_state.setdefault("_credito_cache", {})
    except Exception:  # noqa: BLE001
        return fn()
    if chave not in cache:
        if len(cache) > 30:
            cache.clear()
        cache[chave] = fn()
    return cache[chave]


def _assinatura(resultado: dict) -> str:
    r = resultado["resumo"]
    base = {k: r[k] for k in ("custo_inicial_r", "prob_vpl_pos_com_carbono", "prob_inadimplencia",
                              "vpl_com_carbono_p10_p50_p90", "remocao_liquida_tco2e")}
    return hashlib.md5(json.dumps(base, sort_keys=True, default=str).encode()).hexdigest()[:12]


def render_credito_p2p(st, cenario, resultado: dict, perfis_sel=None, lang: str = "pt"):
    t = T[lang]
    st.subheader(t["titulo"])
    for col, html in zip(st.columns(3), estilo.cartoes_passos(t["passos"])):
        col.markdown(html, unsafe_allow_html=True)
    st.write("")
    st.markdown(t["intro"])
    sig = _assinatura(resultado)
    c0 = float(resultado["componentes"]["custo_inicial"])

    # ------------------------------------------------------------------ 1. operação
    with st.container(border=True):
        st.markdown(f"**{t['s1']}**")
        a1, a2, a3 = st.columns(3)
        valor = a1.number_input(t["valor"], 0.0, max(c0 * 3, 1.0), c0, max(round(c0 / 100, -2), 100.0),
                                help=t["valor_h"], key="cp_valor")
        tol = a2.slider(t["tol"], 0.02, 0.40, 0.10, 0.01, help=t["tol_h"], key="cp_tol")
        reserva = a3.slider(t["reserva"], 0.0, 1.0, 0.0, 0.05, help=t["reserva_h"], key="cp_reserva")
        st.caption(t["enq"])
        b1, b2, b3, b4 = st.columns(4)
        perfil = PerfilProdutor(
            pronaf=b1.checkbox(t["pronaf"], False, key="cp_pronaf"),
            pronamp=b2.checkbox(t["pronamp"], False, key="cp_pronamp"),
            cooperado=b3.checkbox(t["cooperado"], True, key="cp_coop"),
            associado_credito=b4.checkbox(t["associado"], True, key="cp_assoc"))

    if valor <= 0:
        st.info("—")
        return

    # ------------------------------------------------------------------ 2. P2P
    with st.container(border=True):
        st.markdown(f"**{t['s2']}**")
        st.caption(t["s2_txt"])
        p1, p2, p3, p4 = st.columns(4)
        selic = p1.number_input(t["selic"], 0.0, 40.0, 13.75, 0.25, help=t["selic_h"], key="cp_selic") / 100
        tarifa = p2.number_input(t["tarifa_sep"], 0.0, 10.0, 3.0, 0.5, key="cp_tarifa") / 100
        prazo = int(p3.number_input(t["prazo"], 2, 12, 6, 1, key="cp_prazo"))
        carencia = int(p4.number_input(t["carencia"], 0, 3, 1, 1, key="cp_carencia"))
        q1, q2, q3 = st.columns(3)
        res_p2p = q1.slider(t["reserva_p2p"], 0.0, 1.0, 0.5, 0.05, help=t["reserva_h"], key="cp_res_p2p")
        ticket = q2.number_input(t["ticket"], 100.0, 100_000.0, 2_500.0, 100.0, key="cp_ticket")
        usa_lim = q3.checkbox(t["limite"], False, help=t["limite_h"], key="cp_lim")
        lim = q3.number_input(t["limite_v"], 1_000.0, 1_000_000.0, 15_000.0, 1_000.0, key="cp_lim_v") if usa_lim else None
        pp = ParametrosP2P(taxa_referencia_aa=selic, tarifa_tomador_frac=tarifa, prazo_anos=prazo,
                           carencia_anos=min(carencia, prazo - 1), frac_carbono_reserva=res_p2p,
                           ticket_medio_r=ticket, limite_por_credor_r=lim)
        chave = f"p2p|{sig}|{valor:.0f}|{selic:.4f}|{tarifa:.4f}|{prazo}|{carencia}|{res_p2p:.2f}"
        preco = _memo(st, chave, lambda: precificar(resultado, valor, pp))
        pp0 = ParametrosP2P(**{**pp.__dict__, "frac_carbono_reserva": 0.0})
        preco0 = _memo(st, chave + "|0", lambda: precificar(resultado, valor, pp0)) if res_p2p > 0 else preco
        av = preco["avaliacao"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(t["rating"], preco["rating"])
        m2.metric(t["taxa_tom"], _pct(preco["taxa_tomador_aa"], lang))
        m3.metric(t["pd"], _pct(av["prob_inadimplencia"], lang))
        m4.metric(t["tir_inv"], _pct(av["tir_credor_media"], lang), f"{t['alvo']}: {_pct(preco['retorno_alvo_investidor'], lang)}",
                  delta_color="off")
        if preco["listavel"]:
            st.markdown(estilo.cartao_semaforo(
                "verde", t["listavel"], t["listavel_txt"].format(r=preco["rating"], tx=_pct(preco["taxa_tomador_aa"], lang),
                                                                 ri=_pct(av["tir_credor_media"], lang))), unsafe_allow_html=True)
        else:
            st.markdown(estilo.cartao_semaforo("vermelho", t["nao_listavel"], t["nao_listavel_txt"]), unsafe_allow_html=True)

        if res_p2p > 0:
            st.markdown(f"**{t['efeito']}**")
            ef = pd.DataFrame({
                "": [t["sem_res"], t["com_res"] + f" ({_pct(res_p2p, lang, 0)})"],
                t["rating"]: [preco0["rating"], preco["rating"]],
                t["taxa_tom"]: [_pct(preco0["taxa_tomador_aa"], lang), _pct(preco["taxa_tomador_aa"], lang)],
                t["pd"]: [_pct(preco0["avaliacao"]["prob_inadimplencia"], lang), _pct(av["prob_inadimplencia"], lang)],
                t["listavel"]: [t["sim"] if preco0["listavel"] else t["nao"], t["sim"] if preco["listavel"] else t["nao"]],
            })
            st.dataframe(ef, hide_index=True, width="stretch")

        g1, g2 = st.columns([1.3, 1])
        with g1:
            tirs = av["tir_credor"]
            tirs = tirs[np.isfinite(tirs)]
            if len(tirs):
                try:
                    import altair as alt
                    dfh = pd.DataFrame({"tir": np.clip(tirs, -1, 1)})
                    ch = alt.Chart(dfh).mark_bar(color="#2E7D4F").encode(
                        x=alt.X("tir:Q", bin=alt.Bin(maxbins=40), title=t["hist"], axis=alt.Axis(format="%")),
                        y=alt.Y("count()", title=""))
                    st.altair_chart(ch, width="stretch")
                except Exception:  # noqa: BLE001
                    pass
        with g2:
            livro = livro_ofertas(valor, pp)
            st.markdown(f"**{t['livro']}**")
            l1, l2 = st.columns(2)
            l1.metric(t["n_inv"], f"{len(livro)}")
            l2.metric(t["maior"], _pct(float(livro["participacao"].max()) if len(livro) else 0, lang))
            st.caption(f"{t['hhi']}: {livro.attrs.get('hhi', 0):.3f}")
            st.markdown(f"**{t['check']}**")
            for ok, txt in checklist_sep(valor, livro, preco, pp, lang):
                st.markdown(("✅ " if ok else "⚠️ ") + txt)

    # ------------------------------------------------------------------ 3. comparação
    with st.container(border=True):
        st.markdown(f"**{t['s3']}**")
        st.caption(t["s3_txt"])
        linhas = catalogo_padrao()
        with st.expander(t["barter"], expanded=False):
            x1, x2, x3, x4, x5 = st.columns(5)
            bv = x1.number_input(t["b_valor"], 0.0, 1e9, float(valor), 1000.0, key="cp_bv")
            bp = x2.number_input(t["b_saca"], 1.0, 1000.0, 120.0, 1.0, key="cp_bp")
            sacas_ref = float(np.ceil(bv * 1.12 / bp)) if bp > 0 else 0.0
            bs = x3.number_input(t["b_sacas"], 0.0, 1e7, sacas_ref, 10.0, key="cp_bs")
            bn = int(x4.number_input(t["b_safras"], 1, 5, 1, 1, key="cp_bn"))
            bm = int(x5.number_input(t["b_meses"], 1, 24, 10, 1, key="cp_bm"))
            tb = taxa_barter(bv, bs, bp, bn, bm)
            st.metric(t["b_taxa"], _pct(tb, lang))
            st.caption(t["b_txt"])
        for ln in linhas:
            if ln.id == "barter" and np.isfinite(tb):
                ln.taxa_aa, ln.prazo_anos, ln.carencia_anos = float(tb), max(bn, 1), 0
            if ln.id == "p2p":
                ln.taxa_aa, ln.prazo_anos, ln.carencia_anos = (float(preco["taxa_tomador_aa"]), pp.prazo_anos,
                                                               pp.carencia_anos)
                ln.tarifa_frac = pp.tarifa_tomador_frac
                if not preco["listavel"]:
                    ln.exige = "__nao_listavel__"
            if lang == "en":
                ln.nome = NOMES_EN.get(ln.id, ln.nome)

        with st.expander(t["editar"], expanded=False):
            base = pd.DataFrame([{"id": ln.id, "linha": ln.nome, "taxa_pct": round(100 * ln.taxa_aa, 2),
                                  "prazo": ln.prazo_anos, "carencia": ln.carencia_anos,
                                  "tarifa_pct": round(100 * ln.tarifa_frac, 2), "lgd_pct": round(100 * ln.lgd, 0)}
                                 for ln in linhas])
            ed = st.data_editor(base, hide_index=True, disabled=["id", "linha"], key="cp_editor", width="stretch")
            for ln, (_, row) in zip(linhas, ed.iterrows()):
                ln.taxa_aa = float(row["taxa_pct"]) / 100
                ln.prazo_anos = int(row["prazo"])
                ln.carencia_anos = int(min(row["carencia"], row["prazo"] - 1))
                ln.tarifa_frac = float(row["tarifa_pct"]) / 100
                ln.lgd = float(row["lgd_pct"]) / 100

        u1, u2 = st.columns([2, 1])
        arq = u1.file_uploader(t["propostas"], type=["csv"], key="cp_upl")
        u2.download_button(t["modelo"], modelo_csv_bytes(), "modelo_propostas_credito.csv", "text/csv", key="cp_modelo")
        if arq is not None:
            dfp, avisos = ler_propostas(arq)
            for a in avisos:
                st.warning(a)
            linhas += linhas_de_propostas(dfp)

        chave_c = f"cmp|{sig}|{valor:.0f}|{reserva:.2f}|" + "|".join(
            f"{ln.id}:{ln.taxa_aa:.4f}:{ln.prazo_anos}:{ln.carencia_anos}:{ln.tarifa_frac:.4f}:{ln.lgd:.2f}:{ln.exige}"
            for ln in linhas) + f"|{perfil}"
        tab, info = _memo(st, chave_c, lambda: comparar(resultado, linhas, valor, perfil, reserva, tol))
        rec = info["recomendada"]
        if rec:
            r = tab[tab["id"] == rec].iloc[0]
            st.markdown(estilo.cartao_semaforo("verde", t["recomendada"], t["rec_txt"].format(
                l=r["Linha"], c=_pct(r["CET (a.a.)"], lang), p=_pct(r["P(inadimplência)"], lang),
                v=_pct(r["P(VPL > 0) do produtor"], lang, 0))), unsafe_allow_html=True)
        else:
            st.markdown(estilo.cartao_semaforo("vermelho", t["nenhuma"], t["nenhuma_txt"]), unsafe_allow_html=True)

        vis = tab.copy()
        vis["Tipo"] = vis["Tipo"].map(t["tipos"]).fillna(vis["Tipo"])
        vis["Dado"] = vis["Dado"].map(t["status"]).fillna(vis["Dado"])
        vis["Elegível"] = vis["Elegível"].map({True: t["sim"], False: t["nao"]})
        vis["Recomendada"] = vis["Recomendada"].map({True: "★", False: ""})
        for c in ("CET (a.a.)", "P(inadimplência)", "P(VPL > 0) do produtor"):
            vis[c] = vis[c].map(lambda x: _pct(x, lang))
        for c in ("Maior parcela (R$)", "VPL mediano do produtor (R$)"):
            vis[c] = vis[c].map(lambda x: _brl(x, lang))
        cols = ["Recomendada", "Linha", "Tipo", "Elegível", "CET (a.a.)", "Maior parcela (R$)", "P(inadimplência)",
                "P(VPL > 0) do produtor", "VPL mediano do produtor (R$)", "Garantia", "Dado"]
        st.dataframe(vis[cols].rename(columns=t["cols"]), hide_index=True, width="stretch")
        st.caption(t["inelegivel"])
        try:
            import altair as alt
            gd = tab.assign(tipo=tab["Tipo"].map(t["tipos"]).fillna(tab["Tipo"]))
            ch = alt.Chart(gd).mark_circle(size=160, opacity=0.85).encode(
                x=alt.X("CET (a.a.):Q", title=t["graf_x"], axis=alt.Axis(format="%")),
                y=alt.Y("P(inadimplência):Q", title=t["graf_y"], axis=alt.Axis(format="%")),
                color=alt.Color("tipo:N", title=""),
                tooltip=["Linha", alt.Tooltip("CET (a.a.):Q", format=".1%"),
                         alt.Tooltip("P(inadimplência):Q", format=".1%")])
            regra = alt.Chart(pd.DataFrame({"y": [tol]})).mark_rule(strokeDash=[5, 4], color="#B3261E").encode(y="y:Q")
            st.altair_chart(ch + regra, width="stretch")
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------------------ 4. parceiros
    with st.container(border=True):
        st.markdown(f"**{t['s4']}**")
        st.caption(t["s4_txt"])
        reg = registro_padrao()
        dfr = pd.DataFrame([{"id": p.id, "nome": p.nome, "modalidades": p.modalidades, "exemplos": p.exemplos,
                             "canal": p.canal, "endpoint": p.endpoint, "status": p.status} for p in reg])
        edr = st.data_editor(dfr, hide_index=True, disabled=["id", "nome", "modalidades", "exemplos", "status"],
                             column_config={"canal": st.column_config.SelectboxColumn(options=list(CANAIS))},
                             key="cp_parceiros", width="stretch")
        parceiros = [Parceiro(r["id"], r["nome"], p.tipo, r["modalidades"], r["canal"] if r["canal"] in CANAIS else "arquivo",
                              str(r["endpoint"] or ""), p.status, r["exemplos"]) for p, (_, r) in zip(reg, edr.iterrows())]
        escolhidos = st.multiselect(t["escolher"], [p.id for p in parceiros],
                                    default=[p.id for p in parceiros],
                                    format_func=lambda i: next(p.nome for p in parceiros if p.id == i), key="cp_escolha")
        rec_ln = info["detalhes"].get(rec) if rec else None
        cu, bc = cenario.cultura, cenario.biocarvao
        garantias = ["CPR"] + ([f"conta reserva com {round(100 * max(reserva, res_p2p))}% da receita de carbono"]
                               if max(reserva, res_p2p) > 0 else [])
        operacao = {"finalidade": "compra, frete e aplicação de biocarvão", "valor_r": round(valor, 2),
                    "area_ha": cu.area_ha, "cultura": cu.cultura, "dose_t_ha": bc.dose_t_ha,
                    "prazo_anos_desejado": rec_ln["linha"].prazo_anos if rec_ln else pp.prazo_anos,
                    "carencia_anos_desejada": rec_ln["linha"].carencia_anos if rec_ln else pp.carencia_anos,
                    "pagamento": "parcelas anuais na safra", "garantias": garantias,
                    "desembolso": "direto ao fornecedor do biocarvão"}
        rs = resultado["resumo"]
        risco = {"prob_vpl_positivo_com_carbono": round(rs["prob_vpl_pos_com_carbono"], 4),
                 "prob_inadimplencia_linha_recomendada": round(rec_ln["prob_inadimplencia"], 4) if rec_ln else None,
                 "rating_p2p": preco["rating"], "taxa_p2p_aa": round(preco["taxa_tomador_aa"], 4),
                 "biocarvao_elegivel_credito_carbono": bool(rs["biocarvao_elegivel"]),
                 "remocao_liquida_tco2e": round(rs["remocao_liquida_tco2e"], 2),
                 "n_perfis_solo": rs.get("n_perfis_solo", 0), "simulacoes": int(len(resultado["simulacoes"]))}
        pedidos = [pedido_cotacao(p, operacao, risco) for p in parceiros if p.id in escolhidos]
        st.download_button(t["baixar_ped"], json.dumps(pedidos, ensure_ascii=False, indent=2).encode("utf-8"),
                           "pedidos_cotacao_biocredito.json", "application/json", key="cp_ped")
        with st.expander(t["ver_json"], expanded=False):
            st.json(pedidos[0] if pedidos else {})
        com_api = [p for p in parceiros if p.id in escolhidos and p.canal == "api" and p.endpoint]
        if com_api:
            token = st.text_input(t["token"], "", type="password", key="cp_token")
            if st.button(t["enviar_api"], key="cp_enviar"):
                for p in com_api:
                    ped = next(x for x in pedidos if x["parceiro"]["id"] == p.id)
                    st.write(f"{p.nome}: ", enviar(p, ped, token).get("status"))

    st.divider()
    st.subheader(t["estruturas"])
    st.caption(t["estruturas_txt"])


def render_credito_p2p_en(st, cenario, resultado: dict, perfis_sel=None, lang: str = "en"):
    render_credito_p2p(st, cenario, resultado, perfis_sel, "en")
