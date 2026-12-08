"""
Balanço de carbono do biocarvão por tonelada de resíduo seco e por tonelada de biocarvão seco.

Fronteira (do berço ao túmulo do carbono): matéria-prima na porta da usina → pirólise → biocarvão → transporte →
aplicação no solo agrícola. Segue a estrutura do VM0044 v1.2 (Verra, 2025) e do IPCC 2019 Refinement (Vol. 4,
Cap. 2, Apêndice 4):

  C retido no biocarvão  = Y · C_org                                    (t C / t resíduo seco)
  C durável (100 anos)   = Y · C_org · F_perm · (1 − f_fóssil)
  Remoção bruta          = C durável · 44/12                            (t CO2e / t resíduo seco)
  Remoção líquida        = bruta − E_projeto − vazamento − linha de base(=0) − desconto de incerteza

F_perm (fração do C que permanece após 100 anos em solos minerais de lavoura e pastagem):
  * "temperatura" — Tabela 4Ap.2 do IPCC (2019) = Tabela 3 do VM0044 v1.2 (seção 8.2.2.1):
      > 600 °C: 0,89 · 450–600 °C: 0,80 · 350–450 °C: 0,65 · instalação de baixa tecnologia sem
      temperatura medida: 0,56 (VM0044, 8.2.2.2).
  * "equacao" — forma linear F_perm = a − b·H/Corg (tipo Woolf et al., 2021), com coeficientes informados
    pelo usuário conforme a metodologia escolhida.
  * "informado" — valor de laudo (por exemplo, refletância aleatória) ou da metodologia do CRCF/Puro.

Linha de base = 0 (conservador; VM0044 8.1 e CRCF). Vazamento por transporte: o VM0044 (8.3) só exige quando o
percurso de ida e volta passa de 200 km; aqui o transporte é sempre contado (mais conservador).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

C_CO2 = 44.0 / 12.0
GWP_CH4 = 28.0                       # IPCC AR5, 100 anos (VM0044 usa o GWP do programa VCS vigente)
DIESEL_KGCO2_L = 2.68                # combustão de diesel (ordem de grandeza usual em inventários)


def fperm_temperatura(temp_c: float | None, baixa_tecnologia: bool = False) -> float:
    """IPCC 2019 Tabela 4Ap.2 / VM0044 v1.2 Tabela 3 (solo)."""
    if temp_c is None:
        return 0.56 if baixa_tecnologia else 0.65
    if temp_c > 600:
        return 0.89
    if temp_c >= 450:
        return 0.80
    if temp_c > 350:
        return 0.65
    return 0.0                        # abaixo de 350 °C não é biocarvão (IPCC Ap4.1; EBC 10.5, seção 2)


@dataclass
class ParametrosBalanco:
    nome: str = "Casca de arroz"
    c_residuo: float = 0.38            # fração de C no resíduo seco (análise elementar)
    rendimento: float = 0.35           # t biocarvão seco / t resíduo seco
    c_org: float = 0.49                # fração de C orgânico no biocarvão (IPCC Tab. 4Ap.1: casca/palha de arroz 0,49)
    h_corg: float = 0.45               # razão molar H/Corg (laudo)
    o_corg: float = 0.15               # razão molar O/Corg (laudo)
    temp_c: float | None = 550.0       # temperatura de pirólise medida
    alta_tecnologia: bool = True       # reator contínuo com combustão dos gases (CH4 de conversão = 0, VM0044)
    metodo_perm: str = "temperatura"   # temperatura | equacao | informado
    perm_a: float = 1.13
    perm_b: float = 0.46
    fperm_informado: float = 0.80
    f_fossil: float = 0.0              # fração de C não biogênico (teste de radiocarbono quando houver risco)
    kwh_t_residuo: float = 120.0       # eletricidade da planta (pré-tratamento, motores) por t de resíduo seco
    fe_rede_t_mwh: float = 0.0289      # fator de emissão do SIN (MCTI, abr./2025: 0,0289 tCO2/MWh)
    diesel_partida_l_t_bc: float = 5.0  # combustível fóssil de partida por t de biocarvão
    ch4_baixa_tec_t_t_bc: float = 0.049  # VM0044 Eq. 9, padrão quando o tipo de forno é desconhecido
    km_residuo: float = 0.0            # distância resíduo → usina (só ida, km)
    km_biocarvao: float = 100.0        # distância usina → lavoura (só ida, km)
    fe_caminhao_kg_tkm: float = 0.10   # caminhão pesado, kgCO2e por t·km (ordem de grandeza)
    diesel_aplicacao_l_t_bc: float = 3.0
    kwh_moagem_t_bc: float = 20.0
    desconto_incerteza: float = 0.0    # fração descontada por incerteza/buffer (0 a 0,2)


def calcular(p: ParametrosBalanco) -> dict:
    """Devolve o balanço por t de resíduo seco e por t de biocarvão, com cada parcela nomeada."""
    if p.metodo_perm == "equacao":
        fperm = max(0.0, min(1.0, p.perm_a - p.perm_b * p.h_corg))
    elif p.metodo_perm == "informado":
        fperm = p.fperm_informado
    else:
        fperm = fperm_temperatura(p.temp_c, not p.alta_tecnologia)
    y = p.rendimento
    c_ret = y * p.c_org                                   # t C retido / t resíduo
    c_dur = c_ret * fperm * (1 - p.f_fossil)              # t C durável / t resíduo
    bruta_res = c_dur * C_CO2                             # t CO2e / t resíduo
    # emissões por t de biocarvão
    e = {
        "eletricidade": (p.kwh_t_residuo / y + p.kwh_moagem_t_bc) / 1000 * p.fe_rede_t_mwh,
        "partida": p.diesel_partida_l_t_bc * DIESEL_KGCO2_L / 1000,
        "ch4_conversao": 0.0 if p.alta_tecnologia else p.ch4_baixa_tec_t_t_bc * GWP_CH4,
        "transporte": (p.km_residuo / y + p.km_biocarvao) * p.fe_caminhao_kg_tkm / 1000,
        "aplicacao": p.diesel_aplicacao_l_t_bc * DIESEL_KGCO2_L / 1000,
    }
    e_bc = sum(e.values())
    bruta_bc = bruta_res / y if y > 0 else 0.0
    antes_desc_bc = bruta_bc - e_bc
    desconto_bc = max(antes_desc_bc, 0.0) * p.desconto_incerteza
    liquida_bc = antes_desc_bc - desconto_bc
    return {
        "fperm": fperm,
        "c_residuo_t": p.c_residuo,                       # t C / t resíduo
        "c_retido_t": c_ret,
        "rendimento_carbono": c_ret / p.c_residuo if p.c_residuo else float("nan"),
        "c_duravel_t": c_dur,
        "bruta_tco2e_t_residuo": bruta_res,
        "bruta_tco2e_t_bc": bruta_bc,
        "emissoes_tco2e_t_bc": e,
        "emissoes_total_t_bc": e_bc,
        "desconto_t_bc": desconto_bc,
        "liquida_tco2e_t_bc": liquida_bc,
        "liquida_tco2e_t_residuo": liquida_bc * y,
        "potencial_maximo_tco2e_t_residuo": p.c_residuo * C_CO2,   # todo o C da biomassa
    }


def cascata(r: dict, base: str = "residuo") -> list[tuple[str, float]]:
    """Itens da cascata (t CO2e por t de resíduo ou de biocarvão), na ordem do balanço."""
    f = r["c_retido_t"] / r["c_residuo_t"] if base == "residuo" else 1.0
    y = r["bruta_tco2e_t_residuo"] / r["bruta_tco2e_t_bc"] if r["bruta_tco2e_t_bc"] else 0
    k = y if base == "residuo" else 1.0
    c_res_co2 = r["c_residuo_t"] * C_CO2
    if base == "residuo":
        itens = [("c_biomassa", c_res_co2),
                 ("perda_pirolise", -(r["c_residuo_t"] - r["c_retido_t"]) * C_CO2),
                 ("nao_duravel", -(r["c_retido_t"] - r["c_duravel_t"]) * C_CO2)]
    else:
        c_bc = r["c_retido_t"] / y * C_CO2 if y else 0
        itens = [("c_biocarvao", c_bc), ("nao_duravel", -(c_bc - r["bruta_tco2e_t_bc"]))]
    for nome, v in r["emissoes_tco2e_t_bc"].items():
        itens.append((nome, -v * k))
    itens.append(("desconto", -r["desconto_t_bc"] * k))
    return itens


def para_dict(p: ParametrosBalanco) -> dict:
    return asdict(p)
