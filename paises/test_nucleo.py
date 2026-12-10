"""Testes do núcleo do BioCrédito Agro (sem interface). Rodar com: python -m pytest -q"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import paises  # noqa: E402
from balanco_carbono import ParametrosBalanco, calcular, fperm_temperatura  # noqa: E402
from credito import LinhaCredito, cet, cronograma, taxa_barter  # noqa: E402
from escala import amostras_necessarias, carbono_lotes, exemplo_lotes  # noqa: E402
from simulador import Cenario, simular  # noqa: E402


def test_fperm_classes_ipcc_vm0044():
    assert fperm_temperatura(650) == 0.89
    assert fperm_temperatura(550) == 0.80
    assert fperm_temperatura(400) == 0.65
    assert fperm_temperatura(300) == 0.0


def test_balanco_casca_de_arroz():
    r = calcular(ParametrosBalanco())
    assert r["liquida_tco2e_t_residuo"] == pytest.approx(0.488, abs=0.005)
    assert r["liquida_tco2e_t_bc"] == pytest.approx(1.395, abs=0.01)


def test_cronograma_quita_divida():
    a, s = cronograma(100_000, 0.10, 6, 1, 8)
    assert a[1] == pytest.approx(10_000)
    assert s[6] == pytest.approx(0, abs=1e-6)


def test_cet_igual_taxa_sem_tarifa():
    linha = LinhaCredito("x", "x", "oficial", 0.10, 6, 1, 0.0)
    assert cet(50_000, linha, 8)[0] == pytest.approx(0.10, abs=1e-6)
    linha.tarifa_frac = 0.02
    assert cet(50_000, linha, 8)[0] > 0.10


def test_taxa_barter():
    assert taxa_barter(100_000, 1000, 110, 1, 12) == pytest.approx(0.10, abs=1e-6)


def test_lotes_pendencias():
    d = carbono_lotes(exemplo_lotes())
    assert (d["status"] == "pendente").sum() == 2
    assert d.loc[d["status"] == "verificável", "tco2e_liquido"].gt(0).all()


def test_amostras_necessarias_decresce_com_efeito():
    assert amostras_necessarias(1.0, 0.5) > amostras_necessarias(1.0, 1.0) >= 2


@pytest.mark.parametrize("codigo", paises.listar())
def test_pacotes_validos(codigo):
    assert paises.validar(paises.carregar(codigo)) == []


def test_temperado_sem_ganho_de_produtividade():
    pac = paises.carregar("GB")
    c = paises.montar_cenario(pac, "trigo", n_simulacoes=500)
    r = simular(c, paises.perfis_reino_unido())
    assert r["resumo"]["resposta_media_usada"] == 0.0


def test_simulacao_reprodutivel():
    c = Cenario()
    c.simulacao.n_simulacoes = 500
    a = simular(c)["resumo"]["prob_vpl_pos_com_carbono"]
    b = simular(c)["resumo"]["prob_vpl_pos_com_carbono"]
    assert a == b


def test_projecao_continua_e_base_mundo():
    import numpy as np
    import soilgrids
    import solos_mundo
    x1, y1 = soilgrids.projetar([40.7437], [10.0])
    x2, y2 = soilgrids.projetar([40.7439], [10.0])
    assert abs(x1[0] - x2[0]) < 200 and abs(y1[0] - y2[0]) < 200   # pixel = 5000 m
    base = solos_mundo.carregar()
    assert base["pais"].nunique() >= 20 and len(base) > 4000
    assert set(base["classe_resposta"]) <= {"alta", "media", "baixa"}
    assert solos_mundo.clima_predominante(solos_mundo.perfis_pais(base, "DE")) == "temperado"
    assert np.all(base["ph"].between(3, 10))
