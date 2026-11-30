"""Pré-calcula, para os cenários do artigo (S1–S5) e todos os mercados, a chance de retorno de cada município
do PR e SC (perfis BDsolos + complemento SoilGrids). Gera mercados_cenarios.csv, usado pela aba Mercados.
Uso: python precalc_mercados.py   (alguns minutos)"""
import sys
import time
import warnings
from pathlib import Path

import pandas as pd

from assistente import montar_cenario
from bdsolos import carregar_perfis
from mercados import comparar_mercados

AQUI = Path(__file__).parent
CENARIOS = {"S4": ("sem_adubacao", "verde", 2.0), "S2": ("sem_adubacao", "lenhoso", 2.0),
            "S3": ("sem_adubacao", "lodo", 2.0), "S5": ("sem_adubacao", "verde", 1.0),
            "S1": ("completa", "lenhoso", 2.0)}
UFS, MINP, NSIM = ("PR", "SC"), 3, int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
COLS = ["uf", "municipio", "lat", "lon", "n_perfis", "n_estimados", "fonte_solo", "aumento_pct_ano1",
        "credito_tco2e_ha", "ph_mediano", "prob_vpl_sem_carbono", "prob_vpl_com_carbono"]

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    perfis = carregar_perfis(str(AQUI / "perfis_bdsolos_0_20.csv"), soilgrids=True)
    partes = []
    for k, (adub, bio, dose) in CENARIOS.items():
        t0 = time.time()
        c = montar_cenario("soja", adub, bio, n_simulacoes=NSIM)
        c.biocarvao.dose_t_ha = dose
        _, rankings = comparar_mercados(c, perfis, ufs=UFS, min_perfis=MINP, n_simulacoes=NSIM)
        for mk, r in rankings.items():
            partes.append(r[[x for x in COLS if x in r]].assign(cenario=k, mercado=mk))
        print(k, f"{time.time() - t0:.0f}s", flush=True)
    out = pd.concat(partes, ignore_index=True)
    out["nsim"] = NSIM
    out.round(4).to_csv(AQUI / "mercados_cenarios.csv", index=False)
    print(out.groupby(["cenario", "mercado"]).apply(lambda d: int((d.prob_vpl_com_carbono >= 0.7).sum())).unstack())
