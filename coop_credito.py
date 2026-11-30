"""
Estruturas de crédito que reduzem a inadimplência da carteira da cooperativa: retenção da parcela na entrega da
safra, seguro rural, prazo alinhado à safra e captação mais barata. Mostra o efeito acumulado de cada uma no
risco de atraso, na perda esperada e no número de cooperados viáveis. Textos em PT e EN.
"""

from __future__ import annotations

import io
import warnings

import numpy as np
import pandas as pd

import estilo
from assistente import montar_cenario, perfil_talhao, semaforo
from bdsolos import filtrar
from coop_emissoes import taxa_efetiva
from simulador import simular

T = {
    "pt": {
        "titulo": "🛡️ Estruturas de crédito: como reduzir o risco de atraso",
        "intro": "A fintech decide pelo risco da carteira. Cada estrutura abaixo é algo que a cooperativa e a fintech "
                 "podem combinar; o app mostra o efeito acumulado no risco de atraso, na perda esperada e em quantos "
                 "cooperados ficam viáveis.",
        "param": "Parâmetros das estruturas (hipóteses para negociar)",
        "ret_frac": "Retenção: parte da margem que vai à parcela (%)", "ret_lgd": "Retenção: perda se houver atraso (%)",
        "seg_perda": "Seguro: perda na quebra de safra após indenização (%)", "seg_premio": "Seguro: prêmio (R$/ha/ano)",
        "car": "Carência (anos)", "prazo": "Prazo total (anos)", "juros": "Juros com captação mais barata (% ao ano)",
        "passos": ["Atual", "+ Retenção na entrega da safra", "+ Seguro rural", "+ Prazo alinhado à safra",
                   "+ Captação mais barata"],
        "desc": ["Condições informadas no painel (juros, preço do biocarvão), 6 anos, 1 de carência, sem retenção nem seguro.",
                 "A cooperativa desconta a parcela quando o produtor entrega a safra; em caso de atraso, recupera "
                 "nas entregas seguintes.",
                 "Seguro rural (ou Proagro) cobre a maior parte da perda em ano de quebra climática.",
                 "Mais carência e prazo: as parcelas ficam menores e começam quando o ganho de produção já apareceu.",
                 "Recursos mais baratos (pré-venda de carbono, fundos climáticos, linhas de bancos de fomento)."],
        "col": {"passo": "Estrutura", "risco": "Risco de atraso", "perda": "Perda esperada (% do crédito)",
                "viaveis": "Cooperados viáveis", "o_que": "O que muda"},
        "grafico": "**Risco de atraso da carteira a cada estrutura acrescentada**",
        "conclusao": "Com todas as estruturas, o risco médio de atraso cai de **{a}** para **{b}** e a perda esperada, "
                     "de **{c}** para **{d}** do crédito; os cooperados viáveis passam de **{e}** para **{f}**.",
        "nota": "Retenção é modelada como maior parte da margem destinada à parcela e menor perda em caso de atraso; "
                "seguro, como menor perda de produção na quebra, com prêmio anual. Ajuste os valores com a "
                "seguradora e a fintech.",
    },
    "en": {
        "titulo": "🛡️ Credit structures: how to reduce late-payment risk",
        "intro": "The fintech decides on portfolio risk. Each structure below is something the cooperative and the "
                 "fintech can agree on; the app shows the cumulative effect on late-payment risk, expected loss and "
                 "how many members remain viable.",
        "param": "Structure parameters (assumptions to negotiate)",
        "ret_frac": "Withholding: share of margin going to the instalment (%)",
        "ret_lgd": "Withholding: loss if payment is late (%)",
        "seg_perda": "Insurance: crop-failure loss after indemnity (%)", "seg_premio": "Insurance: premium (R$/ha/year)",
        "car": "Grace period (years)", "prazo": "Total term (years)", "juros": "Interest with cheaper funding (% per year)",
        "passos": ["Current", "+ Withholding at harvest delivery", "+ Crop insurance", "+ Term aligned with harvest",
                   "+ Cheaper funding"],
        "desc": ["Conditions entered in the dashboard (interest, biochar price), 6 years, 1 grace year, no withholding or insurance.",
                 "The cooperative deducts the instalment when the farmer delivers the harvest; if late, it recovers "
                 "from later deliveries.",
                 "Crop insurance (or Proagro) covers most of the loss in a climate-failure year.",
                 "Longer grace and term: smaller instalments starting once the yield gain has appeared.",
                 "Cheaper funds (carbon pre-sale, climate funds, development-bank lines)."],
        "col": {"passo": "Structure", "risco": "Late-payment risk", "perda": "Expected loss (% of credit)",
                "viaveis": "Viable members", "o_que": "What changes"},
        "grafico": "**Portfolio late-payment risk as each structure is added**",
        "conclusao": "With all structures, average late-payment risk falls from **{a}** to **{b}** and expected loss "
                     "from **{c}** to **{d}** of credit; viable members go from **{e}** to **{f}**.",
        "nota": "Withholding is modelled as a larger share of margin going to the instalment and a lower loss if "
                "late; insurance as a smaller yield loss in crop failure, with an annual premium. Adjust the values "
                "with the insurer and the fintech.",
    },
}


def _ajustar(c, passo: int, q: dict):
    if passo >= 1:
        c.cultura.frac_margem_comprometivel = q["ret_frac"]
        c.emprestimo.lgd = q["ret_lgd"]
    if passo >= 2:
        c.cultura.perda_quebra_frac = q["seg_perda"]
        c.cultura.margem_base_r_ha -= q["seg_premio"]
        c.cultura.economia_calcario_r_ha_ano -= q["seg_premio"]
    if passo >= 3:
        c.emprestimo.carencia_anos = int(q["car"])
        c.emprestimo.prazo_anos = int(q["prazo"])
        c.simulacao.horizonte_anos = max(c.simulacao.horizonte_anos, int(q["prazo"]))
    if passo >= 4:
        c.emprestimo.taxa_anual = q["juros"]
    return c


def avaliar_estruturas(d: pd.DataFrame, perfis: pd.DataFrame, preco, frete, juros, dose, taxa_carbono: float,
                       q: dict, nsim: int = 2000) -> pd.DataFrame:
    linhas, cache = [], {}
    for passo in range(5):
        peso_risco = perda = principal = 0.0
        area_tot, viaveis = 0.0, 0
        for _, row in d.iterrows():
            tal = None
            if all(np.isfinite([row.ph, row.v_pct, row.argila_pct, row.c_org_gkg])):
                tal = (row.ph, row.v_pct, row.argila_pct, row.c_org_gkg)
            k = (passo, row.uf, row.municipio, row.cultura, row.adubacao, row.biocarvao, tal)
            if k not in cache:
                g = perfil_talhao(*tal) if tal else filtrar(perfis, uf=row.uf, municipio=row.municipio)
                if g.empty:
                    cache[k] = None
                else:
                    c = montar_cenario(row.cultura, row.adubacao, row.biocarvao, n_simulacoes=nsim)
                    c.biocarvao.preco_r_t, c.biocarvao.frete_r_t, c.biocarvao.dose_t_ha = preco, frete, dose
                    c.emprestimo.taxa_anual = juros
                    c.carbono.taxas_frac = taxa_carbono
                    c = _ajustar(c, passo, q)
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", RuntimeWarning)
                        r = simular(c, g)["resumo"]
                    cache[k] = (r["prob_inadimplencia"], r["perda_esperada_pct_principal"],
                                r["principal_p2p_r"] / c.cultura.area_ha, r["prob_vpl_pos_com_carbono"])
            res = cache[k]
            if res is None:
                continue
            pi, pe, princ_ha, p = res
            a = float(row.area_ha)
            peso_risco += pi * a
            area_tot += a
            perda += pe * princ_ha * a
            principal += princ_ha * a
            viaveis += semaforo(p) == "verde"
        linhas.append({"passo": passo, "risco": peso_risco / area_tot if area_tot else np.nan,
                       "perda": perda / principal if principal else np.nan, "viaveis": viaveis})
    return pd.DataFrame(linhas)


def _pct(x: float, lang: str) -> str:
    s = f"{100 * x:.1f}%"
    return s.replace(".", ",") if lang == "pt" else s


def render_credito(st, d: pd.DataFrame, perfis: pd.DataFrame, preco, frete, juros, dose, taxa_carbono: float,
                   lang: str = "pt"):
    t = T[lang]
    st.divider()
    st.subheader(t["titulo"])
    st.markdown(t["intro"])
    with st.expander(t["param"], expanded=False):
        a1, a2, a3, a4 = st.columns(4)
        q = {
            "ret_frac": a1.number_input(t["ret_frac"], 10.0, 100.0, 85.0, 5.0, key="cr_rf") / 100,
            "ret_lgd": a2.number_input(t["ret_lgd"], 0.0, 100.0, 25.0, 5.0, key="cr_rl") / 100,
            "seg_perda": a3.number_input(t["seg_perda"], 0.0, 100.0, 10.0, 5.0, key="cr_sp") / 100,
            "seg_premio": a4.number_input(t["seg_premio"], 0.0, 1000.0, 50.0, 10.0, key="cr_pr"),
        }
        b1, b2, b3 = st.columns(3)
        q["car"] = b1.number_input(t["car"], 0, 4, 2, 1, key="cr_car")
        q["prazo"] = b2.number_input(t["prazo"], 2, 12, 8, 1, key="cr_prazo")
        q["juros"] = b3.number_input(t["juros"], 0.0, 40.0, 10.0, 0.5, key="cr_juros") / 100

    @st.cache_data(show_spinner="…")
    def _calc(d_json, preco, frete, juros, dose, taxa_carbono, q_items):
        dd = pd.read_json(io.StringIO(d_json), orient="records", dtype=False)
        for col in ("area_ha", "ph", "v_pct", "argila_pct", "c_org_gkg"):
            dd[col] = pd.to_numeric(dd[col], errors="coerce")
        return avaliar_estruturas(dd, perfis, preco, frete, juros, dose, taxa_carbono, dict(q_items))

    res = _calc(d.to_json(orient="records", force_ascii=False), preco, frete, juros, dose, taxa_carbono,
                tuple(sorted(q.items())))
    c = t["col"]
    tab = pd.DataFrame({c["passo"]: t["passos"], c["risco"]: res["risco"], c["perda"]: res["perda"],
                        c["viaveis"]: res["viaveis"], c["o_que"]: t["desc"]})
    cfg = {}
    if hasattr(st, "column_config"):
        cc = st.column_config
        cfg = {c["risco"]: cc.ProgressColumn(c["risco"], min_value=0, max_value=1, format="percent"),
               c["perda"]: cc.NumberColumn(c["perda"], format="percent"),
               c["o_que"]: cc.TextColumn(c["o_que"], width="large")}
    st.dataframe(tab, hide_index=True, width="stretch", column_config=cfg)
    st.markdown(t["grafico"])
    graf = pd.DataFrame({c["passo"]: [f"{i + 1}. {p}" for i, p in enumerate(t["passos"])],
                         c["risco"]: 100 * res["risco"]})
    try:
        st.bar_chart(graf, x=c["passo"], y=c["risco"], color=estilo.VERDE, sort=False)
    except Exception:
        st.bar_chart(graf.set_index(c["passo"]))
    a, b = res.iloc[0], res.iloc[-1]
    st.markdown(t["conclusao"].format(a=_pct(a.risco, lang), b=_pct(b.risco, lang), c=_pct(a.perda, lang),
                                      d=_pct(b.perda, lang), e=int(a.viaveis), f=int(b.viaveis)))
    st.caption(t["nota"])
