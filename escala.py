"""
Verificação no campo, carteira de créditos e expansão nacional.

1. Fertilidade: compara amostras de solo e produtividade antes/depois em talhões com biocarvão e em faixas-controle
   (diferença em diferenças), com intervalo de confiança e cálculo do número de amostras necessário.
2. Carbono entregue: cada lote de biocarvão aplicado vira t CO2e (C_org × F_perm × 44/12 − emissões), com as
   verificações exigidas pelas metodologias (laudo, H/C_org ≤ 0,7, temperatura e coordenadas).
3. Carteira e venda: volume por status, receita com venda antecipada e antecipação de recebíveis por cooperativa
   de crédito, e divisão entre cooperados, cooperativa e plataforma.
4. Expansão: com os resultados pré-calculados dos 616 municípios com perfis medidos, projeta área, remoção e volume
   de crédito rural por estado para um cenário de adesão de cooperativas.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from balanco_carbono import fperm_temperatura

INDICADORES = {"ph": "pH", "v_pct": "V%", "corg_pct": "C orgânico (%)", "produtividade_t_ha": "Produtividade (t/ha)"}


# --------------------------------------------------------------------------- 1. fertilidade

def exemplo_amostras(n_talhoes: int = 12, semente: int = 3) -> pd.DataFrame:
    """Dados de EXEMPLO (não medidos) no formato esperado: um registro por talhão, tratamento e período."""
    rng = np.random.default_rng(semente)
    linhas = []
    for i in range(n_talhoes):
        base = {"ph": rng.normal(4.9, 0.3), "v_pct": rng.normal(42, 8), "corg_pct": rng.normal(1.6, 0.3),
                "produtividade_t_ha": rng.normal(3.4, 0.4)}
        efeito = {"ph": 0.25, "v_pct": 6.0, "corg_pct": 0.18, "produtividade_t_ha": 0.30}
        for trat in ("biocarvao", "controle"):
            for per in ("antes", "depois"):
                reg = {"cooperado": f"C{i // 3 + 1:02d}", "talhao": f"T{i + 1:02d}", "tratamento": trat, "periodo": per}
                for k, v in base.items():
                    ruido = rng.normal(0, {"ph": 0.12, "v_pct": 3.0, "corg_pct": 0.08, "produtividade_t_ha": 0.25}[k])
                    ganho = efeito[k] if (trat == "biocarvao" and per == "depois") else 0.0
                    deriva = 0.05 * (per == "depois") * (k == "produtividade_t_ha")
                    reg[k] = round(v + ganho + deriva + ruido, 3)
                linhas.append(reg)
    return pd.DataFrame(linhas)


def verificar_fertilidade(df: pd.DataFrame, confianca: float = 0.95) -> pd.DataFrame:
    """Diferença em diferenças pareada por talhão: (depois − antes) no biocarvão menos (depois − antes) no controle."""
    out = []
    for col, nome in INDICADORES.items():
        if col not in df.columns:
            continue
        p = df.pivot_table(index="talhao", columns=["tratamento", "periodo"], values=col, aggfunc="mean")
        need = [("biocarvao", "antes"), ("biocarvao", "depois"), ("controle", "antes"), ("controle", "depois")]
        if not all(c in p.columns for c in need):
            # sem controle: só antes/depois no biocarvão
            if ("biocarvao", "antes") in p.columns and ("biocarvao", "depois") in p.columns:
                d = (p[("biocarvao", "depois")] - p[("biocarvao", "antes")]).dropna()
                metodo = "antes/depois (sem controle)"
            else:
                continue
        else:
            d = ((p[("biocarvao", "depois")] - p[("biocarvao", "antes")])
                 - (p[("controle", "depois")] - p[("controle", "antes")])).dropna()
            metodo = "diferença em diferenças"
        n = len(d)
        if n < 2:
            continue
        media, ep = float(d.mean()), float(d.std(ddof=1) / np.sqrt(n))
        tcrit = float(stats.t.ppf(0.5 + confianca / 2, n - 1))
        pval = float(stats.ttest_1samp(d, 0.0).pvalue)
        base_media = float(p[("biocarvao", "antes")].mean()) if ("biocarvao", "antes") in p.columns else np.nan
        out.append({"indicador": col, "nome": nome, "n_talhoes": n, "efeito": media,
                    "ic_inf": media - tcrit * ep, "ic_sup": media + tcrit * ep, "p_valor": pval,
                    "efeito_rel": media / base_media if base_media else np.nan, "metodo": metodo,
                    "confirmado": (media - tcrit * ep) > 0, "desvio_padrao": float(d.std(ddof=1))})
    return pd.DataFrame(out)


def amostras_necessarias(desvio: float, efeito: float, alfa: float = 0.05, poder: float = 0.80) -> int:
    """Talhões pareados para detectar `efeito` com o desvio-padrão das diferenças `desvio` (teste t bilateral)."""
    if efeito <= 0 or desvio <= 0:
        return 0
    z = stats.norm.ppf(1 - alfa / 2) + stats.norm.ppf(poder)
    n = int(np.ceil((z * desvio / efeito) ** 2))
    for _ in range(50):  # correção para t
        z_t = stats.t.ppf(1 - alfa / 2, max(n - 1, 1)) + stats.t.ppf(poder, max(n - 1, 1))
        n_novo = int(np.ceil((z_t * desvio / efeito) ** 2))
        if n_novo == n:
            break
        n = n_novo
    return max(n, 2)


# --------------------------------------------------------------------------- 2. carbono por lote

def exemplo_lotes(n: int = 10, semente: int = 5) -> pd.DataFrame:
    rng = np.random.default_rng(semente)
    df = pd.DataFrame({
        "lote": [f"L{i + 1:03d}" for i in range(n)],
        "cooperado": [f"C{(i % 4) + 1:02d}" for i in range(n)],
        "data_aplicacao": pd.date_range("2027-03-01", periods=n, freq="7D").strftime("%Y-%m-%d"),
        "t_biocarvao_seco": rng.uniform(8, 30, n).round(1),
        "corg": rng.normal(0.49, 0.03, n).round(3),
        "h_corg": rng.normal(0.45, 0.08, n).round(2),
        "temp_c": rng.choice([550, 560, 600, 620], n),
        "lat": rng.normal(-28.9, 0.08, n).round(5),
        "lon": rng.normal(-49.6, 0.08, n).round(5),
        "laudo": ["sim"] * (n - 2) + ["não", "sim"],
    })
    df.loc[n - 1, "lat"] = np.nan  # um lote sem coordenada, para mostrar a pendência
    return df


def carbono_lotes(df: pd.DataFrame, emissoes_t_por_t: float = 0.042, h_c_max: float = 0.70) -> pd.DataFrame:
    d = df.copy()
    d["fperm"] = [fperm_temperatura(float(t)) if pd.notna(t) else fperm_temperatura(None) for t in d["temp_c"]]
    d["tco2e_bruto"] = d["t_biocarvao_seco"] * d["corg"] * d["fperm"] * 44 / 12
    d["tco2e_liquido"] = (d["tco2e_bruto"] - emissoes_t_por_t * d["t_biocarvao_seco"]).clip(lower=0)
    pend = []
    for _, r in d.iterrows():
        p = []
        if str(r.get("laudo", "")).strip().lower() not in ("sim", "yes", "s", "y", "1", "true"):
            p.append("laudo")
        if pd.isna(r.get("h_corg")) or r["h_corg"] > h_c_max:
            p.append("H/C_org")
        if pd.isna(r.get("temp_c")) or r["temp_c"] <= 350:
            p.append("temperatura")
        if pd.isna(r.get("lat")) or pd.isna(r.get("lon")):
            p.append("coordenadas")
        pend.append(", ".join(p))
    d["pendencias"] = pend
    d["status"] = np.where(d["pendencias"] == "", "verificável", "pendente")
    return d


# --------------------------------------------------------------------------- 3. carteira e venda

@dataclass
class Venda:
    preco_usd_t: float = 136.0          # média ponderada de biocarvão (CDR.fyi, 2026); usar a do contrato
    cambio: float = 5.40
    taxas_frac: float = 0.12            # registro, verificação por lote e plataforma de venda
    frac_pre_venda: float = 0.0         # parte vendida antes da emissão (contrato de compra antecipada)
    desconto_pre_venda: float = 0.20
    frac_antecipada: float = 0.0        # parte da receita esperada antecipada pela cooperativa de crédito
    taxa_antecipacao_aa: float = 0.16
    meses_ate_emissao: int = 9
    frac_cooperados: float = 0.70       # divisão da receita líquida
    frac_cooperativa: float = 0.24
    frac_plataforma: float = 0.06


def receita_venda(t_co2e: float, v: Venda) -> dict:
    pre = t_co2e * v.frac_pre_venda
    spot = t_co2e - pre
    bruto_r = (spot * v.preco_usd_t + pre * v.preco_usd_t * (1 - v.desconto_pre_venda)) * v.cambio
    liquido_r = bruto_r * (1 - v.taxas_frac)
    antecipado_r = liquido_r * v.frac_antecipada
    custo_ant_r = antecipado_r * ((1 + v.taxa_antecipacao_aa) ** (v.meses_ate_emissao / 12) - 1)
    final_r = liquido_r - custo_ant_r
    return {"t_co2e": t_co2e, "bruto_r": bruto_r, "liquido_r": liquido_r, "antecipado_r": antecipado_r,
            "custo_antecipacao_r": custo_ant_r, "final_r": final_r,
            "cooperados_r": final_r * v.frac_cooperados, "cooperativa_r": final_r * v.frac_cooperativa,
            "plataforma_r": final_r * v.frac_plataforma}


# --------------------------------------------------------------------------- 4. expansão nacional

def expansao(pre: pd.DataFrame, cultura: str, adubacao: str, biocarvao: str, adesao: pd.DataFrame,
             limiar: float = 0.70, min_perfis: int = 3, custo_r_ha: float = 0.0, dose_t_ha: float = 2.0) -> pd.DataFrame:
    """adesao: colunas uf, cooperativas, ha_por_cooperativa, adesao_frac. Usa só municípios viáveis."""
    r = pre[(pre.cultura == cultura) & (pre.adubacao == adubacao) & (pre.biocarvao == biocarvao)
            & (pre.n_perfis >= min_perfis)]
    viaveis = r[r.prob_vpl_com_carbono >= limiar]
    g = r.groupby("uf").agg(municipios=("municipio", "nunique")).join(
        viaveis.groupby("uf").agg(viaveis=("municipio", "nunique"), credito_ha=("credito_tco2e_ha", "mean"),
                                  aumento_pct=("aumento_pct_ano1", "mean"), prob=("prob_vpl_com_carbono", "mean")),
        how="left").fillna({"viaveis": 0}).reset_index()
    d = g.merge(adesao, on="uf", how="left").fillna({"cooperativas": 0, "ha_por_cooperativa": 0, "adesao_frac": 0})
    d["ha"] = d["cooperativas"] * d["ha_por_cooperativa"] * d["adesao_frac"]
    d.loc[d["viaveis"] == 0, "ha"] = 0.0
    d["tco2e"] = d["ha"] * d["credito_ha"].fillna(0)
    d["biocarvao_t"] = d["ha"] * dose_t_ha
    d["credito_rural_r"] = d["ha"] * custo_r_ha
    return d.sort_values("tco2e", ascending=False).reset_index(drop=True)


def adesao_padrao(pre: pd.DataFrame, cultura: str, adubacao: str, biocarvao: str, limiar: float = 0.70,
                  min_perfis: int = 3) -> pd.DataFrame:
    """Cenário inicial editável: 1 cooperativa por estado com município viável, 2.000 ha cada, 10% de adesão."""
    r = pre[(pre.cultura == cultura) & (pre.adubacao == adubacao) & (pre.biocarvao == biocarvao)
            & (pre.n_perfis >= min_perfis) & (pre.prob_vpl_com_carbono >= limiar)]
    ufs = sorted(r.uf.dropna().unique())
    return pd.DataFrame({"uf": ufs, "cooperativas": 1, "ha_por_cooperativa": 2000.0, "adesao_frac": 0.10})
