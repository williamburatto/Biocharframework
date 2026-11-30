"""
Economia de uma usina de biocarvão em agroindústria ou cooperativa: custo nivelado do biocarvão, preço de
equilíbrio, VPL, TIR e payback. O resíduo é da própria agroindústria; o calor da pirólise substitui combustível.

Todos os valores padrão são PONTOS DE PARTIDA para substituir pela cotação do fornecedor do reator e pelos
dados da planta (não são dados de um equipamento específico).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class ParametrosUsina:
    residuo_t_ano: float = 5000.0         # resíduo seco disponível (t/ano)
    rendimento: float = 0.35              # t de biocarvão por t de resíduo seco
    custo_residuo_r_t: float = 0.0        # 0 se o resíduo é próprio; inclua coleta e transporte se houver
    capex_r: float = 6_000_000.0          # reator, secador, moagem, galpão, instalação
    vida_anos: int = 15
    taxa_desconto: float = 0.12
    opex_fixo_r_ano: float = 600_000.0    # equipe, seguros, administração
    opex_var_r_t: float = 150.0           # manutenção, eletricidade, embalagem por t de biocarvão
    calor_gj_t_residuo: float = 6.0       # energia térmica disponível por t de resíduo seco
    calor_aproveitado: float = 0.6        # fração do calor que substitui combustível na planta
    valor_calor_r_gj: float = 30.0        # custo do combustível substituído (lenha, cavaco, GLP), R$/GJ
    preco_venda_r_t: float = 800.0        # preço do biocarvão vendido à cooperativa (R$/t, na usina)
    tco2e_t_biocarvao: float = 1.7        # do modelo do app (depende do tipo de biocarvão)
    preco_carbono_usd_t: float = 138.0
    cambio: float = 5.40
    taxas_carbono: float = 0.12
    parcela_carbono_usina: float = 0.05   # parte da receita de carbono que fica com a usina (titularidade)
    anos_rampa: int = 1                   # ano 1 a 50% da produção


def fator_recuperacao(taxa: float, n: int) -> float:
    return taxa / (1 - (1 + taxa) ** -n) if taxa > 0 else 1 / n


def calcular(p: ParametrosUsina) -> dict:
    prod = p.residuo_t_ano * p.rendimento                              # t biocarvão / ano
    calor = p.residuo_t_ano * p.calor_gj_t_residuo * p.calor_aproveitado * p.valor_calor_r_gj
    carbono = prod * p.tco2e_t_biocarvao * p.preco_carbono_usd_t * p.cambio * (1 - p.taxas_carbono) \
        * p.parcela_carbono_usina
    custos = {
        "capex": p.capex_r * fator_recuperacao(p.taxa_desconto, p.vida_anos),
        "fixo": p.opex_fixo_r_ano,
        "variavel": p.opex_var_r_t * prod,
        "residuo": p.custo_residuo_r_t * p.residuo_t_ano,
    }
    bruto = sum(custos.values())
    custo_nivelado = (bruto - calor) / prod if prod > 0 else np.nan          # R$/t, já abatido o calor
    equilibrio = custo_nivelado - (carbono / prod if prod > 0 else 0.0)       # preço mínimo de venda

    anos = np.arange(p.vida_anos + 1)
    fator_prod = np.ones(p.vida_anos + 1)
    fator_prod[0] = 0.0
    if p.anos_rampa >= 1 and p.vida_anos >= 1:
        fator_prod[1] = 0.5
    receita = fator_prod * (prod * p.preco_venda_r_t + calor + carbono)
    gasto = fator_prod * (custos["variavel"] + custos["residuo"]) + np.where(anos > 0, p.opex_fixo_r_ano, 0.0)
    fluxo = receita - gasto
    fluxo[0] -= p.capex_r
    desc = (1 + p.taxa_desconto) ** -anos
    vpl = float(fluxo @ desc)
    acumulado = np.cumsum(fluxo)
    payback = next((int(a) for a, v in zip(anos, acumulado) if v >= 0 and a > 0), None)
    return {
        "producao_t": prod, "custos_ano": custos, "calor_r_ano": calor, "carbono_usina_r_ano": carbono,
        "custo_nivelado_r_t": custo_nivelado, "preco_equilibrio_r_t": equilibrio, "vpl_r": vpl,
        "tir": tir(fluxo), "payback_anos": payback, "fluxo": fluxo,
    }


def tir(fluxo: np.ndarray) -> float:
    """TIR por bisseção (nan se não houver troca de sinal)."""
    def vpl(r):
        return float(np.sum(fluxo / (1 + r) ** np.arange(len(fluxo))))
    a, b = -0.9, 3.0
    fa, fb = vpl(a), vpl(b)
    if np.sign(fa) == np.sign(fb):
        return float("nan")
    for _ in range(100):
        m = (a + b) / 2
        fm = vpl(m)
        if np.sign(fm) == np.sign(fa):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def curva_preco(p: ParametrosUsina, precos) -> list[tuple[float, float]]:
    from copy import deepcopy
    out = []
    for v in precos:
        q = deepcopy(p)
        q.preco_venda_r_t = float(v)
        out.append((float(v), calcular(q)["vpl_r"]))
    return out
