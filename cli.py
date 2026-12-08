"""
Linha de comando do BioCrédito Agro: roda a simulação sem interface, para qualquer país com pacote em `paises/`.

Exemplos:
    python cli.py --pais GB --solo-uk Arable --cultura trigo --saida resultado.json
    python cli.py --pais GLOBAL --solo perfis.csv --cultura milho --dose 3
    python cli.py --config biocredito_GB_trigo.json        # arquivo exportado pela aba "Outros países"
"""

from __future__ import annotations

import argparse
import json
import sys

import pandas as pd

import paises
from simulador import simular


def executar(cfg: dict) -> dict:
    pac = cfg.get("pacote") or paises.carregar(cfg["pais"])
    prob = paises.validar(pac)
    if prob:
        raise ValueError("Pacote inválido: " + "; ".join(prob))
    if cfg.get("solo"):
        solo, _ = paises.validar_solo(pd.DataFrame(cfg["solo"]))
    elif cfg.get("solo_csv"):
        solo, _ = paises.validar_solo(pd.read_csv(cfg["solo_csv"]))
    elif cfg.get("solo_uk"):
        solo = paises.perfis_reino_unido(cfg["solo_uk"])
    else:
        solo = None
    rota = next((r for r in pac["rotas_carbono"] if r["id"] == cfg.get("rota_carbono")), pac["rotas_carbono"][0])
    cultura = cfg.get("cultura") or next(iter(pac["culturas"]))
    cen = paises.montar_cenario(pac, cultura, cfg.get("tipo_biocarvao", "estrutural"), float(cfg.get("dose_t_ha", 2.0)),
                                float(cfg.get("area_ha", 50.0)), (rota["preco_usd_min"], rota["preco_usd_max"]),
                                cfg.get("manejo_adubacao", "completa"), int(cfg.get("n_simulacoes", 5000)))
    res = simular(cen, solo)
    return {"configuracao": {k: v for k, v in cfg.items() if k != "pacote"} | {"pais": pac["codigo"]},
            "resultado": paises.resumo_resultado(pac, res)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="BioCrédito Agro — simulação por país")
    ap.add_argument("--config", help="JSON exportado pela aba Outros países")
    ap.add_argument("--pais", default="GLOBAL", choices=paises.listar())
    ap.add_argument("--solo", help="CSV de perfis no esquema de paises.ESQUEMA_SOLO")
    ap.add_argument("--solo-uk", help="Zonas do UK Countryside Survey: Arable ou 'Improved grassland'")
    ap.add_argument("--cultura")
    ap.add_argument("--tipo-biocarvao", default="estrutural", choices=["estrutural", "nutriente"])
    ap.add_argument("--dose", type=float, default=2.0)
    ap.add_argument("--area", type=float, default=50.0)
    ap.add_argument("--adubacao", default="completa", choices=["completa", "parcial", "sem_adubacao"])
    ap.add_argument("--rota")
    ap.add_argument("--simulacoes", type=int, default=5000)
    ap.add_argument("--saida", help="arquivo JSON de saída (padrão: tela)")
    a = ap.parse_args(argv)
    if a.config:
        with open(a.config, encoding="utf-8") as f:
            cfg = json.load(f)
        cfg = cfg.get("configuracao", cfg)
    else:
        cfg = {"pais": a.pais, "solo_csv": a.solo, "solo_uk": a.solo_uk, "cultura": a.cultura,
               "tipo_biocarvao": a.tipo_biocarvao, "dose_t_ha": a.dose, "area_ha": a.area,
               "manejo_adubacao": a.adubacao, "rota_carbono": a.rota, "n_simulacoes": a.simulacoes}
    out = json.dumps(executar(cfg), ensure_ascii=False, indent=2, default=float)
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as f:
            f.write(out)
    else:
        sys.stdout.write(out + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
