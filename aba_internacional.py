"""
Aba "Outros países" (PT/EN): o mesmo framework com o pacote de um país (paises/*.json) e perfis de solo do usuário.
"""

from __future__ import annotations

import copy
import hashlib
import json

import numpy as np
import pandas as pd

import estilo
import paises
from credito import PerfilProdutor, comparar
from simulador import simular

ROTULO_INTERNACIONAL = "Outros países"
ROTULO_INTERNACIONAL_EN = "Other countries"

T = {
    "pt": {
        "titulo": "Outros países",
        "passos": [("solo", "Escolha o país", "Cada país tem um pacote com moeda, culturas, custos, rotas de carbono e "
                    "linhas de crédito, com a fonte de cada valor."),
                   ("carbono", "Traga o seu solo", "Planilha de perfis no esquema do app, zonas do UK Countryside Survey "
                    "ou entrada manual."),
                   ("credito", "Mesmo método", "Simulação, carbono e crédito são os mesmos usados no Brasil.")],
        "s1": "1. País", "pais": "Pacote do país",
        "situacao": {"revisado": "Valores revisados com fontes", "exemplo": "Pacote de exemplo: confirme os valores marcados",
                     "modelo": "Modelo para um novo país: preencha os valores"},
        "confirmar": "Confirmar antes de usar", "fontes": "Fontes do pacote", "editar": "Editar valores do pacote",
        "cambio": "Moeda local por US$", "culturas": "Culturas (moeda local)", "bio_preco": "Biocarvão (por t)",
        "bio_frete": "Frete (por t)", "bio_aplic": "Aplicação (por ha)", "desc": "Taxa de desconto (% a.a.)",
        "clima": "Resposta de produtividade", "clima_op": {"tropical": "tropical (literatura de solos tropicais)",
                                                          "temperado": "temperado: sem ganho médio (Jeffery et al., 2017)"},
        "baixar_pac": "Baixar pacote editado (JSON)", "pac_txt": "Para incluir um país no repositório, salve o pacote em "
                      "paises/<código>.json e abra um pull request com as fontes.",
        "s2": "2. Solo", "fonte_solo": "Origem dos perfis", "f_upl": "Planilha de perfis (CSV)",
        "f_uk": "UKCEH Countryside Survey 2024 (zonas)", "f_man": "Entrada manual",
        "upl": "Perfis de solo (CSV)", "modelo": "Baixar modelo de perfis", "esquema": "Esquema dos perfis",
        "ph": "pH em água", "v": "Saturação por bases (%)", "arg": "Argila (%)", "corg": "C orgânico (g/kg)",
        "n_perfis": "Perfis usados", "uso_uk": "Uso do solo (UK)",
        "s3": "3. Simulação", "cultura": "Cultura", "tipo": "Biocarvão", "tipo_op": {"estrutural": "lenhoso ou palha",
                                                                                      "nutriente": "rico em nutrientes"},
        "dose": "Dose (t/ha)", "adub": "Adubação", "adub_op": {"completa": "completa", "parcial": "parcial",
                                                               "sem_adubacao": "sem adubação"},
        "area": "Área (ha)", "rota": "Rota de crédito de carbono", "nsim": "Simulações",
        "temperado_txt": "Clima temperado: o app não atribui ganho de produtividade; o resultado depende do carbono.",
        "p_sem": "P(VPL > 0) sem carbono", "p_com": "P(VPL > 0) com carbono", "resp": "Ganho de produtividade (ano 1)",
        "rem": "Remoção (t CO₂e/ha)", "custo": "Custo inicial", "vpl": "VPL mediano com carbono",
        "verde": "Vale a pena nas condições simuladas", "amarelo": "Depende das condições",
        "vermelho": "Não vale a pena nas condições simuladas",
        "veredito_txt": "Probabilidade de VPL positivo com carbono: {p}. Moeda: {m}.",
        "s4": "4. Fontes de crédito do pacote", "s5": "5. Reproduzir e citar",
        "baixar_res": "Baixar configuração e resultado (JSON)",
        "cli_txt": "O mesmo cálculo roda sem interface: `python cli.py --config configuracao.json`.",
        "sem_solo": "Carregue perfis de solo ou use a entrada manual.",
        "status_txt": "Pacote {c} — {s}. Revisado em {d}.",
    },
    "en": {
        "titulo": "Other countries",
        "passos": [("solo", "Choose the country", "Each country has a pack with currency, crops, costs, carbon routes and "
                    "credit lines, with the source of each value."),
                   ("carbono", "Bring your soil", "A profile file in the app schema, UK Countryside Survey zones or "
                    "manual entry."),
                   ("credito", "Same method", "Simulation, carbon and credit are the same as for Brazil.")],
        "s1": "1. Country", "pais": "Country pack",
        "situacao": {"revisado": "Reviewed values with sources", "exemplo": "Example pack: confirm the flagged values",
                     "modelo": "Template for a new country: fill in the values"},
        "confirmar": "Confirm before use", "fontes": "Pack sources", "editar": "Edit pack values",
        "cambio": "Local currency per US$", "culturas": "Crops (local currency)", "bio_preco": "Biochar (per t)",
        "bio_frete": "Freight (per t)", "bio_aplic": "Application (per ha)", "desc": "Discount rate (% p.a.)",
        "clima": "Yield response", "clima_op": {"tropical": "tropical (tropical-soil literature)",
                                                "temperado": "temperate: no average gain (Jeffery et al., 2017)"},
        "baixar_pac": "Download edited pack (JSON)", "pac_txt": "To add a country to the repository, save the pack as "
                      "paises/<code>.json and open a pull request with the sources.",
        "s2": "2. Soil", "fonte_solo": "Profile source", "f_upl": "Profile file (CSV)",
        "f_uk": "UKCEH Countryside Survey 2024 (zones)", "f_man": "Manual entry",
        "upl": "Soil profiles (CSV)", "modelo": "Download profile template", "esquema": "Profile schema",
        "ph": "pH (water)", "v": "Base saturation (%)", "arg": "Clay (%)", "corg": "Organic C (g/kg)",
        "n_perfis": "Profiles used", "uso_uk": "Land use (UK)",
        "s3": "3. Simulation", "cultura": "Crop", "tipo": "Biochar", "tipo_op": {"estrutural": "woody or straw",
                                                                               "nutriente": "nutrient-rich"},
        "dose": "Rate (t/ha)", "adub": "Fertilisation", "adub_op": {"completa": "full", "parcial": "partial",
                                                                    "sem_adubacao": "none"},
        "area": "Area (ha)", "rota": "Carbon credit route", "nsim": "Simulations",
        "temperado_txt": "Temperate climate: the app assigns no yield gain; the result depends on carbon.",
        "p_sem": "P(NPV > 0) without carbon", "p_com": "P(NPV > 0) with carbon", "resp": "Yield gain (year 1)",
        "rem": "Removal (t CO₂e/ha)", "custo": "Upfront cost", "vpl": "Median NPV with carbon",
        "verde": "Worth it under the simulated conditions", "amarelo": "Depends on conditions",
        "vermelho": "Not worth it under the simulated conditions",
        "veredito_txt": "Probability of positive NPV with carbon: {p}. Currency: {m}.",
        "s4": "4. Credit sources in the pack", "s5": "5. Reproduce and cite",
        "baixar_res": "Download configuration and result (JSON)",
        "cli_txt": "The same calculation runs without the interface: `python cli.py --config configuration.json`.",
        "sem_solo": "Load soil profiles or use manual entry.",
        "status_txt": "Pack {c} — {s}. Reviewed on {d}.",
    },
}

CULTURAS_EN = {"soja": "soybean", "milho": "maize", "feijão": "common bean", "arroz irrigado": "irrigated rice",
               "trigo": "wheat"}


def _fmt(x: float, lang: str, casas: int = 0) -> str:
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") if lang == "pt" else s


def _pct(x: float, lang: str) -> str:
    s = f"{100 * x:.1f}%"
    return s.replace(".", ",") if lang == "pt" else s


def _memo(st, chave, fn):
    cache = st.session_state.setdefault("_intl_cache", {})
    if chave not in cache:
        if len(cache) > 20:
            cache.clear()
        cache[chave] = fn()
    return cache[chave]


def render_internacional(st, lang: str = "pt"):
    t = T[lang]
    st.subheader(t["titulo"])
    for col, html in zip(st.columns(3), estilo.cartoes_passos(t["passos"])):
        col.markdown(html, unsafe_allow_html=True)
    st.write("")

    # ------------------------------------------------------------------ 1. país
    with st.container(border=True):
        st.markdown(f"**{t['s1']}**")
        cods = paises.listar()
        cod = st.selectbox(t["pais"], cods, format_func=lambda c: f"{c} — {paises.carregar(c)['nome'][lang]}",
                           key="in_pais")
        pac = copy.deepcopy(paises.carregar(cod))
        sit = pac.get("situacao_dados", "modelo")
        cor = {"revisado": "verde", "exemplo": "amarelo", "modelo": "amarelo"}.get(sit, "amarelo")
        st.markdown(estilo.cartao_semaforo(cor, t["situacao"].get(sit, sit), t["status_txt"].format(
            c=cod, s=pac["fonte_solo"][lang], d=pac.get("revisado_em", "—"))), unsafe_allow_html=True)
        if pac.get("a_confirmar"):
            st.caption(f"{t['confirmar']}: " + ", ".join(pac["a_confirmar"]))
        with st.expander(t["editar"], expanded=sit != "revisado"):
            e1, e2, e3, e4, e5 = st.columns(5)
            pac["cambio_moeda_por_usd"] = e1.number_input(t["cambio"], 0.0001, 100000.0,
                                                          float(pac["cambio_moeda_por_usd"]), key=f"in_fx_{cod}")
            pac["biocarvao"]["preco_t"] = e2.number_input(t["bio_preco"], 0.0, 1e7, float(pac["biocarvao"]["preco_t"]),
                                                          key=f"in_bp_{cod}")
            pac["biocarvao"]["frete_t"] = e3.number_input(t["bio_frete"], 0.0, 1e7, float(pac["biocarvao"]["frete_t"]),
                                                          key=f"in_bf_{cod}")
            pac["biocarvao"]["aplicacao_ha"] = e4.number_input(t["bio_aplic"], 0.0, 1e7,
                                                               float(pac["biocarvao"]["aplicacao_ha"]), key=f"in_ba_{cod}")
            pac["taxa_desconto"] = e5.number_input(t["desc"], 0.0, 60.0, 100 * float(pac["taxa_desconto"]), 0.5,
                                                   key=f"in_td_{cod}") / 100
            pac["clima_resposta"] = st.radio(t["clima"], ["tropical", "temperado"],
                                             index=0 if pac["clima_resposta"] == "tropical" else 1,
                                             format_func=lambda k: t["clima_op"][k], horizontal=True, key=f"in_cl_{cod}")
            st.caption(t["culturas"])
            cdf = pd.DataFrame([{"cultura": k, **v} for k, v in pac["culturas"].items()])
            ced = st.data_editor(cdf, hide_index=True, num_rows="dynamic", key=f"in_cult_{cod}", width="stretch")
            pac["culturas"] = {r["cultura"]: {k: float(r[k]) for k in ("produtividade_t_ha", "preco_t", "cv_preco",
                                                                         "margem_ha") if pd.notna(r.get(k))}
                               for _, r in ced.iterrows() if str(r.get("cultura", "")).strip()}
            st.download_button(t["baixar_pac"], json.dumps(pac, ensure_ascii=False, indent=2).encode("utf-8"),
                               f"{cod}.json", "application/json", key=f"in_dl_pac_{cod}")
            st.caption(t["pac_txt"])
        st.caption(f"{t['fontes']}: " + "; ".join(pac.get("fontes", [])))
        prob = paises.validar(pac)
        for p in prob:
            st.warning(p)
        if prob:
            return

    # ------------------------------------------------------------------ 2. solo
    with st.container(border=True):
        st.markdown(f"**{t['s2']}**")
        opcoes = ["f_upl", "f_man"] + (["f_uk"] if cod == "GB" else [])
        fonte = st.radio(t["fonte_solo"], opcoes, index=len(opcoes) - 1 if cod == "GB" else 0,
                         format_func=lambda k: t[k], horizontal=True, key=f"in_fs_{cod}")
        solo = None
        if fonte == "f_upl":
            u1, u2 = st.columns([2, 1])
            arq = u1.file_uploader(t["upl"], type=["csv"], key="in_upl")
            u2.download_button(t["modelo"], paises.modelo_solo().to_csv(index=False).encode("utf-8"),
                               "modelo_perfis_solo.csv", "text/csv", key="in_mod")
            with st.expander(t["esquema"], expanded=False):
                st.dataframe(pd.DataFrame(list(paises.ESQUEMA_SOLO.items()), columns=["coluna", "descrição"]),
                             hide_index=True, width="stretch")
            if arq is not None:
                solo, avisos = paises.validar_solo(pd.read_csv(arq))
                for a in avisos:
                    st.caption("⚠️ " + a)
        elif fonte == "f_uk":
            uso = st.selectbox(t["uso_uk"], ["Arable", "Improved grassland"], key="in_uso_uk")
            solo = paises.perfis_reino_unido(uso)
        else:
            m1, m2, m3, m4 = st.columns(4)
            ph = m1.number_input(t["ph"], 3.0, 10.0, 5.2, 0.1, key="in_ph")
            v = m2.number_input(t["v"], 1.0, 100.0, 40.0, 1.0, key="in_v")
            arg = m3.number_input(t["arg"], 0.0, 90.0, 30.0, 1.0, key="in_arg")
            corg = m4.number_input(t["corg"], 0.0, 200.0, 15.0, 1.0, key="in_corg")
            solo = pd.DataFrame([{"id_perfil": "manual", "ph": ph, "v_pct": v, "argila_pct": arg, "c_org_gkg": corg,
                                  "fonte": "manual"}])
        if solo is None or solo.empty:
            st.info(t["sem_solo"])
            return
        st.caption(f"{t['n_perfis']}: {len(solo)}")

    # ------------------------------------------------------------------ 3. simulação
    with st.container(border=True):
        st.markdown(f"**{t['s3']}**")
        s1, s2, s3, s4 = st.columns(4)
        culturas = list(pac["culturas"])
        cultura = s1.selectbox(t["cultura"], culturas, format_func=lambda c: CULTURAS_EN.get(c, c) if lang == "en" else c,
                               key=f"in_cu_{cod}")
        tipo = s2.selectbox(t["tipo"], ["estrutural", "nutriente"], format_func=lambda k: t["tipo_op"][k], key="in_tipo")
        dose = s3.number_input(t["dose"], 0.5, 40.0, 2.0, 0.5, key="in_dose")
        area = s4.number_input(t["area"], 1.0, 100000.0, 50.0, 1.0, key="in_area")
        r1, r2, r3 = st.columns(3)
        adub = r1.selectbox(t["adub"], ["completa", "parcial", "sem_adubacao"], format_func=lambda k: t["adub_op"][k],
                            key="in_adub", disabled=pac["clima_resposta"] == "temperado")
        rotas = pac["rotas_carbono"]
        rota_id = r2.selectbox(t["rota"], [r["id"] for r in rotas],
                               format_func=lambda i: next(f"{r['nome']} (US$ {r['preco_usd_min']}–{r['preco_usd_max']})"
                                                          for r in rotas if r["id"] == i), key=f"in_rota_{cod}")
        rota = next(r for r in rotas if r["id"] == rota_id)
        nsim = int(r3.select_slider(t["nsim"], [1000, 2000, 5000, 10000], 5000, key="in_nsim"))
        if pac["clima_resposta"] == "temperado":
            st.caption(t["temperado_txt"])
        cen = paises.montar_cenario(pac, cultura, tipo, dose, area, (rota["preco_usd_min"], rota["preco_usd_max"]),
                                    adub, nsim)
        chave = hashlib.md5(json.dumps([pac, cultura, tipo, dose, area, rota_id, adub, nsim,
                                        solo.to_json()], sort_keys=True, default=str).encode()).hexdigest()
        res = _memo(st, chave, lambda: simular(cen, solo))
        rs = paises.resumo_resultado(pac, res)
        p = rs["prob_vpl_pos_com_carbono"]
        cor = "verde" if p >= 0.70 else ("amarelo" if p >= 0.50 else "vermelho")
        st.markdown(estilo.cartao_semaforo(cor, t[cor], t["veredito_txt"].format(p=_pct(p, lang), m=pac["moeda"])),
                    unsafe_allow_html=True)
        k = st.columns(6)
        sim = pac["simbolo"]
        k[0].metric(t["p_sem"], _pct(rs["prob_vpl_pos_sem_carbono"], lang))
        k[1].metric(t["p_com"], _pct(p, lang))
        k[2].metric(t["resp"], _pct(rs["resposta_media_ano1"], lang))
        k[3].metric(t["rem"], _fmt(rs["remocao_tco2e_ha"], lang, 2))
        k[4].metric(t["custo"], f"{sim} {_fmt(rs['custo_inicial'], lang)}")
        k[5].metric(t["vpl"], f"{sim} {_fmt(rs['vpl_com_carbono_p10_p50_p90'][1], lang)}")

    # ------------------------------------------------------------------ 4. crédito
    with st.container(border=True):
        st.markdown(f"**{t['s4']}**")
        linhas = paises.linhas_credito(pac, lang)
        valor = float(rs["custo_inicial"])
        tab, info = _memo(st, chave + "|cred", lambda: comparar(res, linhas, valor, PerfilProdutor(), 0.0, 0.10))
        vis = tab[["Linha", "Taxa (a.a.)", "CET (a.a.)", "P(inadimplência)", "P(VPL > 0) do produtor",
                   "Recomendada"]].copy()
        for c in ("Taxa (a.a.)", "CET (a.a.)", "P(inadimplência)", "P(VPL > 0) do produtor"):
            vis[c] = vis[c].map(lambda x: _pct(x, lang))
        vis["Recomendada"] = vis["Recomendada"].map({True: "★", False: ""})
        if lang == "en":
            vis.columns = ["Line", "Rate (p.a.)", "Effective cost (p.a.)", "P(default)", "Farmer P(NPV > 0)",
                           "Recommended"]
        st.dataframe(vis, hide_index=True, width="stretch")

    # ------------------------------------------------------------------ 5. reproduzir
    with st.container(border=True):
        st.markdown(f"**{t['s5']}**")
        config = {"pais": cod, "pacote": pac, "cultura": cultura, "tipo_biocarvao": tipo, "dose_t_ha": dose,
                  "area_ha": area, "manejo_adubacao": adub, "rota_carbono": rota_id, "n_simulacoes": nsim,
                  "solo": solo.to_dict(orient="records")}
        saida = {"configuracao": config, "resultado": rs}
        st.download_button(t["baixar_res"], json.dumps(saida, ensure_ascii=False, indent=2, default=float).encode("utf-8"),
                           f"biocredito_{cod}_{cultura}.json", "application/json", key="in_dl_res")
        st.caption(t["cli_txt"])


def render_internacional_en(st, lang: str = "en"):
    render_internacional(st, "en")
