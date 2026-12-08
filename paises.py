"""
Pacotes de país: tudo o que muda de um país para outro fica num arquivo JSON em `paises/`.

Um pacote define moeda e câmbio, se a resposta de produtividade segue a literatura tropical ou temperada, culturas
(produtividade, preço e margem em moeda local), custos do biocarvão, rotas de crédito de carbono abertas no país,
linhas de crédito ao produtor e as fontes de cada valor. O núcleo (simulador, balanço de carbono, árvore de
certificação, crédito e P2P) não muda: para usar o framework em outro país basta copiar `paises/GLOBAL.json`,
preencher os campos e fornecer perfis de solo no esquema de `ESQUEMA_SOLO`.

Clima: em solos temperados a meta-análise de Jeffery et al. (2017) não encontrou ganho médio de produtividade; nesses
pacotes o app não atribui ganho de produtividade (só o carbono e a economia de insumos informada entram na conta).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd

from simulador import Cenario

PASTA = Path(__file__).with_name("paises")

ESQUEMA_SOLO = {
    "id_perfil": "identificador do perfil ou amostra (texto)",
    "pais": "código ISO do país (ex.: BR, GB, KE)",
    "regiao": "estado, província ou zona (texto, opcional)",
    "municipio": "município ou distrito (texto, opcional)",
    "lat": "latitude em graus decimais (opcional)",
    "lon": "longitude em graus decimais (opcional)",
    "ph": "pH em água, camada 0–20 cm (obrigatório)",
    "v_pct": "saturação por bases, % (obrigatório; estimado pelo pH se ausente)",
    "argila_pct": "argila, % (opcional)",
    "c_org_gkg": "carbono orgânico, g/kg (opcional)",
    "fonte": "origem do dado (ex.: medido, SoilGrids)",
}

OBRIGATORIOS_PACOTE = ["codigo", "nome", "moeda", "simbolo", "cambio_moeda_por_usd", "clima_resposta", "culturas",
                       "biocarvao", "taxa_desconto", "rotas_carbono", "linhas_credito", "situacao_dados"]


def listar() -> list[str]:
    cods = sorted(p.stem for p in PASTA.glob("*.json"))
    return sorted(cods, key=lambda c: (c != "BR", c == "GLOBAL", c))


def carregar(codigo: str) -> dict:
    with open(PASTA / f"{codigo}.json", encoding="utf-8") as f:
        return json.load(f)


def validar(pacote: dict) -> list[str]:
    """Lista de problemas do pacote (vazia se estiver completo)."""
    prob = [f"campo ausente: {c}" for c in OBRIGATORIOS_PACOTE if c not in pacote]
    if pacote.get("clima_resposta") not in ("tropical", "temperado"):
        prob.append("clima_resposta deve ser 'tropical' ou 'temperado'")
    for nome, c in (pacote.get("culturas") or {}).items():
        for k in ("produtividade_t_ha", "preco_t", "margem_ha"):
            if not isinstance(c.get(k), (int, float)) or c[k] <= 0:
                prob.append(f"cultura {nome}: {k} inválido")
    if not pacote.get("rotas_carbono"):
        prob.append("nenhuma rota de crédito de carbono")
    return prob


# --------------------------------------------------------------------------- solo

def v_pct_de_ph(ph: np.ndarray) -> np.ndarray:
    """Estimativa grosseira de V% pelo pH (relação ajustada em solos brasileiros; usar só sem dado medido)."""
    return np.clip(-104 + 27.6 * np.asarray(ph, dtype=float), 5, 100)


def validar_solo(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    avisos = []
    d = df.copy()
    if "ph" not in d.columns:
        return pd.DataFrame(), ["coluna obrigatória ausente: ph"]
    d["ph"] = pd.to_numeric(d["ph"], errors="coerce")
    fora = ~d["ph"].between(3.0, 10.0)
    if fora.any():
        avisos.append(f"{int(fora.sum())} perfil(is) com pH fora de 3–10 descartado(s).")
        d = d[~fora]
    if "v_pct" not in d.columns or d["v_pct"].isna().all():
        d["v_pct"] = v_pct_de_ph(d["ph"])
        avisos.append("V% estimado pelo pH (relação de solos brasileiros); informe o valor medido se houver.")
    else:
        d["v_pct"] = pd.to_numeric(d["v_pct"], errors="coerce")
        falta = d["v_pct"].isna()
        d.loc[falta, "v_pct"] = v_pct_de_ph(d.loc[falta, "ph"])
    for c in ("argila_pct", "c_org_gkg", "lat", "lon"):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    if "id_perfil" not in d.columns:
        d["id_perfil"] = [f"P{i + 1}" for i in range(len(d))]
    if "fonte" not in d.columns:
        d["fonte"] = "usuário"
    return d.reset_index(drop=True), avisos


def modelo_solo() -> pd.DataFrame:
    return pd.DataFrame([
        {"id_perfil": "P1", "pais": "KE", "regiao": "Nakuru", "municipio": "", "lat": -0.30, "lon": 36.07,
         "ph": 5.2, "v_pct": 38, "argila_pct": 32, "c_org_gkg": 14, "fonte": "medido"},
        {"id_perfil": "P2", "pais": "KE", "regiao": "Nakuru", "municipio": "", "lat": -0.35, "lon": 36.10,
         "ph": 5.6, "v_pct": "", "argila_pct": 28, "c_org_gkg": 11, "fonte": "SoilGrids"},
    ])


def perfis_reino_unido(uso: str | None = "Arable") -> pd.DataFrame:
    """Zonas do UKCEH Countryside Survey 2024 no esquema de solo do app (uma linha por zona e uso)."""
    arq = Path(__file__).with_name("uk_countryside_survey_2024_zonas.csv")
    z = pd.read_csv(arq)
    if uso:
        z = z[z["uso"] == uso]
    df = pd.DataFrame({"id_perfil": z["zona"] + " — " + z["uso"], "pais": "GB", "regiao": z["zona"],
                       "ph": z["ph_mediano"], "c_org_gkg": z["c_gkg_mediano"], "fonte": "UKCEH CS 2024"})
    out, _ = validar_solo(df)
    return out


# --------------------------------------------------------------------------- cenário e crédito

def montar_cenario(pacote: dict, cultura: str, tipo_biocarvao: str = "estrutural", dose_t_ha: float = 2.0,
                   area_ha: float = 50.0, preco_carbono_usd: tuple[float, float] | None = None,
                   manejo_adubacao: str = "completa", n_simulacoes: int = 5000) -> Cenario:
    """Cenário do simulador com os valores do pacote (todas as quantias na moeda local)."""
    c = Cenario()
    cu = pacote["culturas"][cultura]
    c.cultura.cultura = cultura
    c.cultura.area_ha = area_ha
    c.cultura.produtividade_base_t_ha = cu["produtividade_t_ha"]
    c.cultura.preco_cultura_r_t = cu["preco_t"]
    c.cultura.preco_cultura_cv = cu.get("cv_preco", 0.2)
    c.cultura.margem_base_r_ha = cu["margem_ha"]
    bio = pacote["biocarvao"]
    c.biocarvao.dose_t_ha = dose_t_ha
    c.biocarvao.preco_r_t = bio["preco_t"]
    c.biocarvao.frete_r_t = bio["frete_t"]
    c.biocarvao.tipo = tipo_biocarvao
    c.cultura.custo_aplicacao_r_ha = bio["aplicacao_ha"]
    c.carbono.cambio_r_usd = pacote["cambio_moeda_por_usd"]
    rota = pacote["rotas_carbono"][0]
    lo, hi = preco_carbono_usd or (rota["preco_usd_min"], rota["preco_usd_max"])
    c.carbono.preco_min_usd_t, c.carbono.preco_max_usd_t = float(lo), float(hi)
    c.simulacao.taxa_desconto_produtor = pacote["taxa_desconto"]
    c.simulacao.n_simulacoes = n_simulacoes
    c.resposta.manejo_adubacao = manejo_adubacao
    if pacote.get("clima_resposta") == "temperado":
        c.resposta.media = 0.0          # Jeffery et al. (2017): sem ganho médio em clima temperado
        c.resposta.desvio = 0.02
        c.cultura.economia_calcario_r_ha_ano = 0.0
        c.cultura.economia_fert_r_ha_ano = 0.0
    return c


def linhas_credito(pacote: dict, lang: str = "pt"):
    from credito import LinhaCredito, catalogo_padrao
    if pacote.get("linhas_credito") == "catalogo_padrao_br":
        return catalogo_padrao()
    out = []
    for d in pacote.get("linhas_credito", []):
        d = copy.deepcopy(d)
        out.append(LinhaCredito(id=d["id"], nome=d["nome"], tipo=d.get("tipo", "agfintech"), taxa_aa=d["taxa_aa"],
                                prazo_anos=d.get("prazo_anos", 6), carencia_anos=d.get("carencia_anos", 1),
                                tarifa_frac=d.get("tarifa_frac", 0.0), lgd=d.get("lgd", 0.45),
                                garantia=d.get("garantia", ""), status=d.get("status", "estimativa"),
                                fonte=d.get("fonte", "")))
    return out


def resumo_resultado(pacote: dict, resultado: dict) -> dict:
    r = resultado["resumo"]
    return {"pais": pacote["codigo"], "moeda": pacote["moeda"],
            "prob_vpl_pos_sem_carbono": r["prob_vpl_pos_sem_carbono"],
            "prob_vpl_pos_com_carbono": r["prob_vpl_pos_com_carbono"],
            "resposta_media_ano1": r["resposta_media_usada"],
            "remocao_liquida_tco2e": r["remocao_liquida_tco2e"], "remocao_tco2e_ha": r["remocao_tco2e_por_ha"],
            "custo_inicial": r["custo_inicial_r"],
            "vpl_com_carbono_p10_p50_p90": r["vpl_com_carbono_p10_p50_p90"],
            "biocarvao_elegivel": r["biocarvao_elegivel"], "n_perfis_solo": r.get("n_perfis_solo", 0)}
